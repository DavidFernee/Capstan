# Schooner S0 RFC — the security theorem

**Status:** proposal for review. It contains no theorem, proof or implementation claim.
**Date:** 2026-12-02
**Programme:** Schooner / Helm, gate S0 (architecture)
**Builds on:** [ARCHITECTURE.md](ARCHITECTURE.md) (S-01 to S-14),
[THREAT-MODEL.md](THREAT-MODEL.md),
[HELM-ADR-001](../architecture/HELM-ADR-001.md),
[HELM-INVARIANTS](../architecture/HELM-INVARIANTS.md) (HINV ledger),
[HOL-KERNEL](../architecture/HOL-KERNEL.md), [RESEARCH-AGENDA](RESEARCH-AGENDA.md) (R1–R5)

## 1. Purpose

Schooner's goal is an operating system in which an insecure state *provably cannot occur*.
This RFC says exactly what that sentence will mean when it is finally claimed. It sets out the
one statement that all of Schooner's proofs exist to establish, the assumptions that statement
rests on, and the checks that stop the statement itself from being too weak.

The existing documents list the target invariants (S-01 to S-14) and the kernel invariant ledger
(HINV-*). This RFC does not replace them. It joins them into a single formal policy **P**, states
the theorems that together prove P is never violated, and traces every S and HINV entry to the
theorem that will close it.

The proofs can be written quickly: a proof either checks in the HOL kernel or it does not. The
specification is the one part no checker validates. A specification that is too weak would be
proved perfectly and mean little. So this RFC treats the specification as the human-reviewed,
slow-changing core of the programme, and gives it its own gate (section 9) before proof work
begins at scale.

## 2. The claim

When every obligation in this RFC is discharged for an exact release, Schooner may state:

> **For every execution of Schooner release *R* on platform *H*, starting from a configuration that
> satisfies the boot policy, no reachable state violates policy P, information flows between
> domains only as P permits, and every kernel transition completes within its declared work
> bound — assuming the assumption ledger A (section 6).**

Until then, the correct status is the one in ARCHITECTURE.md section 10: UNKNOWN where evidence is
absent. Nothing weaker than the full chain in section 5, down to machine code, may be described as
"Schooner is proved secure".

### What the claim does not say

- That P captures every meaning of "secure". The claim is that P holds. Whether P is the right
  policy is settled by review and by the spec-validation theorems (section 7), not by proof.
- That user decisions are wise. A state in which a user granted a malicious program access to
  their files is *secure under P*. Schooner guarantees that authority is enforced. It does not
  guarantee that authority is granted wisely. Interface design, Anchor and the auth libraries
  address that separately.
- Anything about behaviour outside the assumption ledger, such as faulty hardware, malicious
  firmware, or timing channels before the time-protection work (A7).
- That applications are free of logic errors. Capstan's language guarantees cover each component.
  This theorem covers the isolation between components.

## 3. The abstract model

The proofs are about an abstract state machine. It is written once in Capstan as an executable
reference model and once as a HOL definition, and a theorem proves the two the same.

**State σ** contains:

| Component | Contents | Existing reference |
|---|---|---|
| Objects | typed kernel objects: frames, address spaces, threads, endpoints, notifications, capability nodes, untyped memory, interrupt handlers; each with identity and generation | HINV-CAP-04, S-03 |
| Capability spaces | for each thread, its capabilities: object, generation, rights, derivation parent, revocation epoch | S-01, S-04, R1 |
| Memory | frame ownership; every mapping (address space, virtual page, frame, rights) | HINV-MEM-01..05, S-05 |
| Threads | state, scheduling context, budget, current domain | HINV-SCHED-01..02 |
| IPC | endpoint queues with bounded capacity and in-flight messages | HINV-IPC-01..03, R3 |
| Budgets | the resource ledger from `schooner_budget.cap`, generalised to resource vectors | S-08, R2 |
| Domains | the static partition of threads into security domains, and the policy's permitted flows between domains | S-11 |
| Machine view | the user-visible part of each thread's registers and memory | needed for noninterference |

**Transitions** are kernel entry events: system call, interrupt, page fault and other exceptions,
timer tick, and scheduler choice. Each transition is labelled with the domain that caused it. User
execution between kernel entries is modelled as arbitrary: any user instruction sequence that the
hardware model allows, touching only memory mapped into the running thread's address space.
Treating user code as arbitrary is what makes the proof hold against hostile programs, not just
well-behaved ones.

The first model is **uniprocessor, without DMA**, as in HELM-INVARIANTS (HINV-SMP-01 and
HINV-DEV-01 deferred). Multiprocessor and DMA are later extensions of the same model, not new
models.

## 4. Policy P

P is a conjunction of named predicates. Each one is either a **state invariant** (true of a single
state), a **trace property** (true of whole executions), or a **two-run property** (comparing two
executions, which is how confidentiality is stated). The difference matters: "an insecure state
cannot occur" covers the first kind directly, but confidentiality cannot be expressed as a
property of single states and needs its own form of proof.

### 4.1 State invariants (integrity of the kernel's own bookkeeping)

| Name | Predicate | Closes |
|---|---|---|
| P-OWN | every frame has exactly one owner or is explicitly free; kernel frames are never mapped into user space | HINV-MEM-01, HINV-MEM-03, S-05 |
| P-MAP | every user mapping is backed by a live capability to that frame with at least the mapping's rights; no mapping is writable and executable | HINV-MEM-02, S-05 |
| P-CAP | every capability refers to a live object of the right type and generation; rights never exceed the derivation parent's | HINV-CAP-01, -02, -04, S-01, S-03 |
| P-REV | no capability derived from a revoked one is usable; the revocation epoch is monotonic and never wraps | HINV-CAP-03, S-04 |
| P-IPC | every queue is within capacity; every in-flight message is well formed and holds no capability the sender lacked | HINV-IPC-01..03 |
| P-BUD | resource conservation: for every resource kind, the balances plus spent equal the root total | S-08, HINV-RES-01, R2 |
| P-QUI | no frame is free while any mapping, or any thread's in-progress kernel operation, still refers to it | HINV-MEM-04, S-13 |
| P-WF | structural well-formedness: no dangling references, acyclic derivation tree, consistent queue links | supports all of the above |

### 4.2 Trace properties

| Name | Statement | Closes |
|---|---|---|
| P-AUTH | **authority confinement:** across any execution, the authority a domain can ever hold is contained in the closure of the initial capability distribution under the policy's permitted transfers | S-01, S-02 |
| P-INT | **integrity:** a transition caused by domain *d* changes only state that *d* holds write authority over, directly or through a permitted IPC partner | S-05, S-13 |
| P-ATOM | **failure atomicity:** a rejected transition leaves σ unchanged | HINV-FAIL-01, HINV-MEM-05, HINV-IPC-02 |
| P-WORK | **bounded work:** every transition completes within a declared, configuration-dependent bound on kernel steps | S-10, HINV-IPC-03, HINV-IRQ-01 |

### 4.3 Two-run property (confidentiality)

| Name | Statement | Closes |
|---|---|---|
| P-NI | **noninterference:** for two executions that start in states agreeing on everything domain *d* may observe, and in which the same transitions happen, *d*'s observations stay equal at every step, except for flows the policy explicitly permits into *d* | S-11, HINV-FAIL-02 |

P-NI is proved the standard way, by *unwinding*: a relation "agrees on what *d* may see" is shown
to be preserved by every single transition. That turns a property of whole executions into
lemmas about individual transitions, so it can be proved and checked in parallel like the rest.

P-NI requires a **static domain partition and a domain-aware scheduler** (each domain's time slices
are fixed by the configuration, not by other domains' behaviour). Without that, the scheduler is
itself a channel. This is a design constraint on Helm's scheduler, recorded as decision D2.

## 5. The theorems and the proof chain

| ID | Theorem | Notes |
|---|---|---|
| T1 | **Invariant preservation:** the initial state satisfies P-OWN..P-WF, and every transition preserves them. By induction, every reachable state satisfies them. | This is the precise form of "an insecure state cannot occur". |
| T2 | **Authority confinement** (P-AUTH) | Take–grant style closure; rests on T1. |
| T3 | **Integrity** (P-INT) and **failure atomicity** (P-ATOM) | Per transition. |
| T4 | **Noninterference** (P-NI), by unwinding | Per transition, needs D2. |
| T5 | **Bounded work** (P-WORK) | Structural bound on each transition's kernel steps first. A worst-case execution time on a specific processor comes later and depends on that processor's timing model. |
| T6 | **Refinement 1:** the Capstan implementation of Helm refines the abstract model | Forward simulation, one transition at a time. This is R5. |
| T7 | **Refinement 2:** the RISC-V machine code produced by the Capstan native compiler refines the Capstan semantics of Helm | Supplied by a RISC-V native backend's correctness proof (D1), built by the method now being developed on x86-64 (proof route of RFC Amendment 2), specialised to the kernel's code. |
| T8 | **Platform boundary:** each assembly stub satisfies its written contract against the ISA model | The stubs are listed in an inventory, as ARCHITECTURE.md section 7 requires. A stub that calls or is called by compiled Capstan meets the calling convention that the RISC-V backend's compiler proof states (to be fixed with that backend; on x86-64 it is arguments pushed in order and read from the frame, with the stack limit in the data block), not a platform ABI. |
| T9 | **Transfer:** T1–T5 hold of the machine code running on the ISA model | Composition of T1–T8. Safety and two-run properties carry across refinement. For P-NI this needs refinement that keeps observable behaviour deterministic, which T6–T7 must be stated to give. |

```text
policy P ──(T1..T5)── abstract model ──(T6)── Capstan Helm ──(T7)── machine code ──(T8)── ISA model
                                                               native compiler proof     assembly contracts
```

seL4 reached the same shape. It had to validate each compiled binary separately, because its C
compiler was not proved. T7 is meant to come from the compiler proof once, for every build, but
that holds only after the proof-producing translator generates the native emitter from the proved
definitions (Amendment 2's decision D2, not this RFC's D2). Until then, the link from the proved
compiler model to `compiler/native.cap` is theorem 7 of the end-to-end slice, which compares the
real compiler's output with the proved model's on six fixed test programs. That is weaker than
seL4's binary validation, which checks the actual kernel binary of each verified configuration; T7 needs one of the
two for Helm's own code.

**Proof of record.** Every theorem is checked by the HOL kernel in Capstan, as for the compiler.
Following the three-method decision of 30 November, the *statements* of T1–T9 and of P are also
restated in Lean. Lean holds the statements only, not the proofs: it guards against a statement
being mistranslated, which is exactly the error a checker cannot see.

## 6. Assumption ledger A

Every assumption is listed. It stays in every assurance summary until it is discharged or
consciously accepted.

| ID | Assumption | Reduction path |
|---|---|---|
| A1 | The processor behaves as the ISA model says | The proof ISA is RISC-V, with Sail's golden model as the ISA model (decision D1). Test the model against hardware. Faults, Rowhammer and similar effects are outside this assumption. |
| A2 | The boot loader and firmware hand over the state that the boot contract describes | HINV-BOOT-01..02 for the parts Helm checks. Measured boot later (S-12). |
| A3 | The HOL kernel in Capstan is sound | Its soundness proof against a semantics of HOL (HOL-KERNEL plan D6), plus export and re-checking in an independent checker. This is the most important artefact in the programme and gets the strictest external audit. |
| A4 | The Capstan compiler that builds the HOL kernel compiles it faithfully | Same circularity HOL-KERNEL notes. It is broken by independent re-checking (A3). |
| A5 | Assembly stubs meet their contracts | Becomes T8 once the ISA model exists. Until then: inventory, review and tests. |
| A6 | The initial configuration is the intended policy | The root task's capability distribution *is* the policy in practice. It must be generated from a reviewed, declarative description, and T2 is proved against that description. |
| A7 | No timing, cache or speculative-execution channels | Excluded at first (HINV-SIDE-01). Later: a time-protection obligation (partitioned caches, flushing on domain switch, padded switches), with its own model of the hardware's timing state. |
| A8 | Uniprocessor | Lifted by the multiprocessor extension of the model and HINV-SMP-01. |
| A9 | No device DMA | Lifted only with an IOMMU model and HINV-DEV-01. Until then, DMA-capable devices are disabled. |
| A10 | The compiler proof's own hypotheses hold for Helm | Today's x86-64 compiler theorems cover only an integer subset (with calls in progress), for programs assumed well formed. The stage-2 statements in progress (#741, not yet merged) add hypotheses: every variable is assigned before it is read (`DA`, to be discharged by a planned front-end proof), a stack budget `STKB` with every frame at most 8,192 words (#768), and the runtime's caller modelled by `I_HALT`. The RISC-V proof will state its own, which this row then lists. The x86-64 proof's machine model has no caches, timing or concurrency, so P-NI carried through T7 says nothing about timing channels (see A7). |

[RFC-schooner-driver-model.md](RFC-schooner-driver-model.md) sets out how the hardware rows
are to be reduced: A9 through the driver model and IOMMU (its §5), A7 through instruction-level
containment and time protection (its §6), and what cannot be contained through a published
Trusted Hardware Base manifest (its §7.4). That RFC is a draft, and nothing in this ledger is
discharged by it yet.

### Proof target hardware (decision D1)

HELM-ADR-001 chooses x86-64 under QEMU for H0 boot work, with ARM64 next. That stays right for
early development. For the proofs, A1 needs a formal specification of the ISA, and x86-64 has no
official one. Two ISAs do:

- **RISC-V**, whose golden model is written in Sail, a machine-readable specification language;
  CHERI-RISC-V adds hardware-enforced capabilities.
- **ARM64**, with Arm's own machine-readable architecture specification; Arm's Morello prototypes
  CHERI.

**Decided (D1, §10): RISC-V is the proof ISA.** x86-64 stays the H0 development target, and the
abstract model takes on no x86 assumptions. The choice also bears on any future custom Schooner
hardware. HELM-ADR-001's "ARM64 next" is superseded for the proofs (a handoff for the docs lane).

**D1 and T7 are coupled.** The native compiler proof targets x86-64: its machine model (`x64m`),
`compiler/native.cap` and its theorems so far. If the proof ISA is RISC-V or ARM64, T7 needs a
native backend for that ISA and its own correctness proof, roughly stages 1 to 3 of the
end-to-end proof again against a new machine model. Choosing x86-64 as the proof ISA avoids that
cost but would have left A1 resting on an unofficial specification; D1 accepts the cost of the
second backend and proof.

## 7. Guarding against a weak specification

A proved theorem about a weak P is the main way a programme like this can fail without
noticing. The defences are mandatory and come before the main proofs:

1. **Attack theorems.** For each entry in the threat model, there is a theorem that a concrete
   attack trace is *rejected* by the model: capability forgery, a stale handle after revocation,
   mapping a kernel frame, a rights upgrade through derivation, a covert flow through IPC queue
   state, exhausting another domain's budget. If P cannot rule an attack out, P is too weak.
2. **Mutation of the specification.** Each conjunct of P and each guard in a transition is
   weakened in turn by a tool. Some proof or attack theorem must then fail. A weakening that no
   theorem notices is a gap in the theorems. This follows the nightly mutation-gate ratchet already
   used for the compiler.
3. **Usefulness theorems.** P can be satisfied trivially by a system that does nothing. Theorems
   show that a non-trivial reference configuration satisfies P and can still carry out IPC,
   memory mapping, delegation and revocation, so security has not been bought by removing
   function.
4. **Cross-check with the executable model.** The Capstan reference model and the HOL definition
   are run against the same transition traces, including the existing S1 models
   (`verification/schooner_*.cap`).
5. **Human review.** P, the model and the theorem statements are kept small (target: a few
   thousand lines, about the size of seL4's abstract specification), written to be read, and
   reviewed by David and at least one reviewer outside the project before section 9's gate
   closes.

## 8. Proof engineering

- **One lemma file for each transition and invariant.** "Syscall *s* preserves invariant *i*" is
  a unit of work, so many workers can prove in parallel with few conflicts.
- **Freeze before scaling.** Changing P or the model invalidates proofs broadly. Changes after
  gate S0-T need David's approval, a recorded rationale, and a count of affected lemmas.
- **Incremental checking.** CI re-checks only proofs whose dependencies changed. The full replay
  runs on merge trains and nightly, like the full platform matrix. The proof-check time budget is
  watched from the start, because it grows with the proofs.
- **No admitted lemmas on main.** An unproved obligation is an explicit, listed axiom that a test
  counts. It may not go unnoticed.
- **Traceability.** Every S and HINV entry links to the theorem that closes it, in a
  machine-readable form alongside `docs/rfc/traceability.json`, so gates can be checked by tools.

## 9. Work packages and gate

| Package | Deliverable |
|---|---|
| S0-T1 | Abstract model σ and transitions, in Capstan (executable) and HOL (definitions), with the equivalence theorem |
| S0-T2 | Policy P as HOL definitions, with traceability to S-xx and HINV-xx |
| S0-T3 | Statements of T1–T9, in HOL and restated in Lean |
| S0-T4 | Attack, mutation and usefulness obligations (section 7), stated |
| S0-T5 | Decisions D1–D4 recorded (done, 2 December 2026, §10) |

**Gate S0-T (specification frozen):** S0-T1 to S0-T5 reviewed and approved by David, with outside
review of P. Only after this gate do the T1–T5 proofs begin at scale. T6 starts once the Helm
implementation exists (H1 onward). T7 depends on the native compiler proof covering the language
subset Helm uses (structs, the heap and the collector come after integers, control flow and
calls), on the proof-producing translator (Amendment 2's D2), and, with D1 = RISC-V, on a RISC-V
native backend and its compiler proof. Helm should pin its language subset early.

## 10. Decisions (David, 2 December 2026)

- **D1 Proof ISA: RISC-V.** The proofs target RISC-V, with Sail's golden model as the ISA model for
  A1 and CHERI-RISC-V kept as an option. x86-64 stays the H0 development target. Consequence for
  T7: a RISC-V native backend and its compiler correctness proof join the plan, after the x86-64
  stages that develop the method (see "D1 and T7 are coupled").
- **D2 Confidentiality from the start: yes.** P-NI is proved in the first round, so the static
  domain partition and the domain scheduler are fixed now.
- **D3 Uniprocessor first: yes,** with the model designed so that extending it to several
  processors is additive.
- **D4 Outside reviewer: yes,** for P and the abstract model before gate S0-T.

## 11. Status

Proposal only. No part of P is defined in HOL yet, no theorem in this document is proved, and no
S or HINV entry changes status because of this RFC.
