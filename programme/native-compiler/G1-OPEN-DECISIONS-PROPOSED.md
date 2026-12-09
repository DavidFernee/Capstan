# G1 contracts I03 to I07: open decisions, with proposed answers

Status: **proposal, not decided.** Written 9 December 2026 by the review session from the
contracts sub-agent's reading of the five freeze candidates (#1004, #1006, #1007, #1008, #1009).

Why this file exists. On the morning of 9 December David accepted a set of recommended answers to
the contracts' questions in conversation with the review session. Those recommendations were never
written to the repository, and their text was lost. Only I04-5 survived, because it was implemented
(#1019). This file puts every remaining question, with a proposed answer, in the repository, so
that David's decision is recorded where it applies. Nothing here is a decision until the
"Decision" column is filled in from David's own words.

The contracts hold 37 questions: I03 Q1 to Q5, I04 Q1 to Q9, I05 Q1 to Q8, I06 Q1 to Q7, I07 Q1 to
Q8. One (I04 Q5) is decided. Five are the acknowledgement procedure.

Decisions David has made since, which constrain the answers:

1. The native code generator's emitted code shape will change, and theorems 4 to 6 are re-proved
   once for the final shape. No frozen contract may pin today's stack-machine code shape.
2. S2 stays strict: a file write takes a text type, fixed text or a declared format.
3. All known vulnerability classes should, ultimately, be inexpressible in Capstan.

"Forced" below means those decisions leave one direction.

## Decided

| Q | Decision | Code |
| --- | --- | --- |
| I04 Q5 | When the address space refuses the configured heap limit, running out of the smaller heap stops with status 102, never with the CWE-400 quota message. Decided by David, 9 December 2026. | #1019 complies (it halves the reservation down to 1 MiB, records that it did, and reports 102 when that heap runs out); `main` does not until #1019 lands. |

## Acknowledgement procedure (I03 Q1, I04 Q9, I05 Q8, I06 Q7, I07 Q8)

Agreed in outline on 9 December: an independent reviewer agent of the single session, which did
not write the contract, may act as the acknowledging party. The author must not acknowledge.
Exact wording for the contracts needs David.

## I03 (terminal result)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q2 | Does the single-write producer conform? | Yes, as a restricted producer: within every bound, fails closed with 76. | `verification/ccam_direct_elf.cap` complies; retry is an optional G2 task. | |
| Q3 | Is the 5 s deadline normative? | Rules only; 5 s is the conformance harness's value. | No code change. | |
| Q4 | Codes 3, 4, 5, 9, 10 | Keep assigned, not admitted. | Producer and consumer already reject them. | |
| Q5 | Status 76 in the assembler profile | Leave for v0.1.0; renumber when that profile next changes. | Would change `verification/ccam_native_x64.cap` and `tests/run.sh`. | |

## I04 (memory and resources)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q1 | Freeze I04-R without the instruction schema? | Freeze state, order, ceilings and zeroing; schema in a later version. | Consistent with decision 1. | |
| Q2 | Ceilings (8 regions, 4,096 bytes; 64 MiB, 65,536 objects) | Freeze as the v0.1.0 reference-model ceilings; raising one is a new version. | Models and tests pin them today. | |
| Q3 | Name at a generation or identity ceiling | Keep `scratch_arithmetic_overflow` for v0.1.0; own name later. | A new name changes model tests. | |
| Q4 | Use after close | Keep the two names as coded; deterministic. | No code change. | |
| Q6 | Handles in the native collector | I04-G states properties (root completeness, no false reclaim, zeroing); the address-based runtime implements them; the handle model is a reference model. | Constrained by decision 1: must not pin a representation. | |
| Q7 | Foreign-arena reference | A memory-profile trap; record today's behaviour as a known difference. | Follow-up in `verification/ccam_heap.cap`; changes an expected output. | |
| Q8 | Name `allocation_failed` | Keep. | Renaming changes the store model's tests. | |

## I05 (effects and capabilities)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q1 | Namespace representation | Type and tag suffice; freeze rules, not representation. | Consistent with decision 1. | |
| Q2 | Integer workspace descriptors | Replace with an opaque handle, or retire in favour of `Directory`; until then outside the assured profile. | Forced in direction by decision 3. Not compliant today (`compiler/checker.cap`, `runtime/capstan_rt.h`). | |
| Q3 | `args()` | Freeze with the difference recorded (tracked by #989), fixed before the next I05 version. | Forced in direction by decision 3. Not compliant: returns `List<string>`. | |
| Q4 | W3 (spills) required; is exit in scope? | W3 required, stated as a property, built into the new code generator; controlled exit out of scope. | Constrained by decision 1. No backend complies today. | |
| Q5 | Reference machine's byte output | Specify in a later I05 profile; the direct profile keeps rejecting it. | No conflict with S2 strict. | |
| Q6 | Budget on effect attempts | No separate budget in v0.1.0. | No code change. | |
| Q7 | Classification levels | Leave entirely to the classification RFC. | | |

## I06 (executable)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q1 | Which layouts? | Both, as named layouts, freezing image structure only. | Constrained by decision 1: checks C17 and C23 are today's code shape. | |
| Q2 | Meaning of "SysV" | Object format and process start only. | Forced by decision 1: the calling convention will change. | |
| Q3 | Validator of record for layout S | Python stands as a test validator, not "of record"; G2 extends `tools/native_check.cap`. | Follow-up in `tools/native_check.cap`. | |
| Q4 | Layout P ceilings | The validator's numbers become the contract; the emitter enforces them at G2, with a work bound. | Follow-up in `compiler/native.cap`; not compliant today. | |
| Q5 | Instruction-level validation | An obligation of v0.1.0, due with the re-proof of theorems 4 to 6. | Constrained by decision 1. No validator exists. | |
| Q6 | Unmapped absolute path | Non-conforming for any reproducibility or certificate claim. | Follow-up: `compiler/main.cap` `recorded_name` should refuse or map. | |

## I07 (certificates)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q1 | One certificate class? | Artifact slice only; define the class, with #871 as an instance to be re-pinned. | Constrained by decision 1. | |
| Q2 | Profile digest; `budget: none` | Contract-file digest plus layout name; `none` only when written explicitly; validator limits always recorded. | The record lacks both fields today. | |
| Q3 | Digest framing | Plain SHA-256 for v0.1.0; framed form in the next version. | The second changes every digest. | |
| Q4 | Validator limits | 1 MiB, 4,096 fields, 8 levels; proof default 40 minutes and 6 GB. | As `tests/hol_replay_budget.py` uses. | |
| Q5 | Independent re-checking | Require replay and a manifest entry before `accepted`. | Not met today; note that the replay checker itself has soundness fixes in progress (9 December). | |
| Q6 | Private sources | Always public in v0.1.0. | | |
| Q7 | CI target for the artifact check | Nightly and at release until the code shape is final, then per train. | Nothing calls `tools/artifact_evidence.py` today. | |

## Passages that conflict with the later decisions and must be reworded before any freeze

- **Code shape.** I04 §4.6 rule 3 and its grounding, §3.3 block layout and the native rows of §7;
  I06 checks C17 and C23, §3.2 fixed data offsets and F02's calling convention; I07's treatment of
  the #871 instance (217 bytes at `0x400f94`, eight open fields, the theorem's constants). Each
  should say "the current emitter does X" and state the requirement as a property.
- **S2 strict.** I05 §3.5 and §8 describe `write_file` and its variants as taking a run-time
  `string` and any path.
- **`trust()`.** I05 §8 lists it as a recorded decision and §10 item 6 allows "an audited
  `trust()`"; it is an error under `--release` (#1001) and is to be removed.
