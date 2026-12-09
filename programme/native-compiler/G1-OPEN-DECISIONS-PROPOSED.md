# G1 contracts I03 to I07: open decisions, with proposed answers

Status: **decided.** David accepted the revised set of proposed answers below, with the
acknowledging party being himself or an outside reviewer, on 9 December 2026 at 17:44 AEDT, in his
conversation with the review session (his words: "Yes, thank you.", in answer to "Do you accept
the revised set of proposed answers in `G1-OPEN-DECISIONS-PROPOSED.md`, with the acknowledging
party being you or an outside reviewer?"). The file keeps its name so that references to it hold.
The decisions are written into the five contracts (each contract's last section, and the sections
it names); this file stays the record of what David decided. None of the five is frozen: each
awaits acknowledgement by David or an outside reviewer, and I05 also awaits its two conditions.
Written 9 December 2026 by the review session from the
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

**Governing rule, in David's words (9 December 2026, 17:43 AEDT):** "we're not to go against that
basic design principle", the principle being that all classes of vulnerability are to be
inexpressible. He approved revising five proposed answers that tolerated something the principle
removes. They are marked **Revised** below. A proposed answer that records a known hole and
freezes around it is not acceptable; the hole is closed first.

## Decided

| Q | Decision | Code |
| --- | --- | --- |
| I04 Q5 | When the address space refuses the configured heap limit, running out of the smaller heap stops with status 102, never with the CWE-400 quota message. Decided by David, 9 December 2026. | #1019 complies (it halves the reservation down to 1 MiB, records that it did, and reports 102 when that heap runs out); `main` does not until #1019 lands. |

## Acknowledgement procedure (I03 Q1, I04 Q9, I05 Q8, I06 Q7, I07 Q8)

**Revised.** The first proposal was an independent reviewer agent of the single session. That is
a weak second party: the same model, started by the author's session, under its brief. Proposed
instead: the acknowledging party is outside the authoring session, either David himself or an
outside reviewer he engages (he has used Gemini as one since 9 December). The author, and agents
the author starts, must not acknowledge. **Decided, 9 December 2026:** the acknowledging party is David or an outside reviewer he engages.

## I03 (terminal result)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q2 | Does the single-write producer conform? | Yes, as a restricted producer: within every bound, fails closed with 76. | `verification/ccam_direct_elf.cap` complies; retry is an optional G2 task. | Accepted as proposed. |
| Q3 | Is the 5 s deadline normative? | Rules only; 5 s is the conformance harness's value. | No code change. | Accepted as proposed. |
| Q4 | Codes 3, 4, 5, 9, 10 | Keep assigned, not admitted. | Producer and consumer already reject them. | Accepted as proposed. |
| Q5 | Status 76 in the assembler profile | Leave for v0.1.0; renumber when that profile next changes. | Would change `verification/ccam_native_x64.cap` and `tests/run.sh`. | Accepted as proposed. |

## I04 (memory and resources)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q1 | Freeze I04-R without the instruction schema? | Freeze state, order, ceilings and zeroing; schema in a later version. | Consistent with decision 1. | Accepted as proposed. |
| Q2 | Ceilings (8 regions, 4,096 bytes; 64 MiB, 65,536 objects) | Freeze as the v0.1.0 reference-model ceilings; raising one is a new version. | Models and tests pin them today. | Accepted as proposed. |
| Q3 | Name at a generation or identity ceiling | Keep `scratch_arithmetic_overflow` for v0.1.0; own name later. | A new name changes model tests. | Accepted as proposed. |
| Q4 | Use after close | Keep the two names as coded; deterministic. | No code change. | Accepted as proposed. |
| Q6 | Handles in the native collector | I04-G states properties (root completeness, no false reclaim, zeroing); the address-based runtime implements them; the handle model is a reference model. | Constrained by decision 1: must not pin a representation. | Accepted as proposed. |
| Q7 | Foreign-arena reference | A memory-profile trap; record today's behaviour as a known difference. | Follow-up in `verification/ccam_heap.cap`; changes an expected output. | Accepted as proposed. |
| Q8 | Name `allocation_failed` | Keep. | Renaming changes the store model's tests. | Accepted as proposed. |

## I05 (effects and capabilities)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q1 | Namespace representation | Type and tag suffice; freeze rules, not representation. | Consistent with decision 1. | Accepted as proposed. |
| Q2 | Integer workspace descriptors | **Revised.** Replace with an opaque handle, or retire in favour of `Directory`, **as a condition of freezing I05**. A descriptor that can be forged by its number is not left in the language under an "unassured" label. | Forced by decision 3. Not compliant today (`compiler/checker.cap`, `runtime/capstan_rt.h`); no branch does this yet. | Accepted as proposed. |
| Q3 | `args()` | **Revised.** `args()` returns tainted text **as a condition of freezing I05**. The contract does not freeze around a known injection source. | Forced by decision 3. Not compliant: returns `List<string>`; tracked by #989; waits on the paths and S4 design. | Accepted as proposed. |
| Q4 | W3 (spills) required; is exit in scope? | W3 required, stated as a property, built into the new code generator; controlled exit out of scope. | Constrained by decision 1. No backend complies today. | Accepted as proposed. |
| Q5 | Reference machine's byte output | Specify in a later I05 profile; the direct profile keeps rejecting it. | No conflict with S2 strict. | Accepted as proposed. |
| Q6 | Budget on effect attempts | No separate budget in v0.1.0. | No code change. | Accepted as proposed. |
| Q7 | Classification levels | Leave entirely to the classification RFC. | | Accepted as proposed. |

## I06 (executable)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q1 | Which layouts? | Both, as named layouts, freezing image structure only. | Constrained by decision 1: checks C17 and C23 are today's code shape. | Accepted as proposed. |
| Q2 | Meaning of "SysV" | Object format and process start only. | Forced by decision 1: the calling convention will change. | Accepted as proposed. |
| Q3 | Validator of record for layout S | Python stands as a test validator, not "of record"; G2 extends `tools/native_check.cap`. | Follow-up in `tools/native_check.cap`. | Accepted as proposed. |
| Q4 | Layout P ceilings | The validator's numbers become the contract; the emitter enforces them at G2, with a work bound. | Follow-up in `compiler/native.cap`; not compliant today. | Accepted as proposed. |
| Q5 | Instruction-level validation | An obligation of v0.1.0, due with the re-proof of theorems 4 to 6. | Constrained by decision 1. No validator exists. | Accepted as proposed. |
| Q6 | Unmapped absolute path | Non-conforming for any reproducibility or certificate claim. | Follow-up: `compiler/main.cap` `recorded_name` should refuse or map. | Accepted as proposed. |

## I07 (certificates)

| Q | Question | Proposed answer | Constraint or code | Decision |
| --- | --- | --- | --- | --- |
| Q1 | One certificate class? | Artifact slice only; define the class, with #871 as an instance to be re-pinned. | Constrained by decision 1. | Accepted as proposed. |
| Q2 | Profile digest; `budget: none` | **Revised.** Contract-file digest plus layout name. A certificate always states a budget; there is no `none`. Validator limits always recorded. | An unbounded budget is the unbounded-resource class. The record lacks both fields today. | Accepted as proposed. |
| Q3 | Digest framing | **Revised.** Domain-separated (framed) digests from v0.1.0. | Without framing, the same bytes can be a valid digest of two kinds of thing. The cost named for deferring, that every digest changes, is paid anyway: the #871 record is re-pinned for the new code shape. | Accepted as proposed. |
| Q4 | Validator limits | 1 MiB, 4,096 fields, 8 levels; proof default 40 minutes and 6 GB. | As `tests/hol_replay_budget.py` uses. | Accepted as proposed. |
| Q5 | Independent re-checking | Require replay and a manifest entry before `accepted`. | Not met today; note that the replay checker itself has soundness fixes in progress (9 December). | Accepted as proposed. |
| Q6 | Private sources | Always public in v0.1.0. | | Accepted as proposed. |
| Q7 | CI target for the artifact check | Nightly and at release until the code shape is final, then per train. | Nothing calls `tools/artifact_evidence.py` today. | Accepted as proposed. |

## Effect of the revisions on the freeze

I05 cannot freeze until tainted `args()` and the descriptor replacement exist, so it freezes later
than I03, I04, I06 and I07. That is deliberate.

## Passages that conflict with the later decisions and must be reworded before any freeze

- **Code shape.** I04 §4.6 rule 3 and its grounding, §3.3 block layout and the native rows of §7;
  I06 checks C17 and C23, §3.2 fixed data offsets and F02's calling convention; I07's treatment of
  the #871 instance (217 bytes at `0x400f94`, eight open fields, the theorem's constants). Each
  should say "the current emitter does X" and state the requirement as a property.
- **S2 strict.** I05 §3.5 and §8 describe `write_file` and its variants as taking a run-time
  `string` and any path.
- **`trust()`.** I05 §8 lists it as a recorded decision and §10 item 6 allows "an audited
  `trust()`"; it is an error under `--release` (#1001) and is to be removed.

## Follow-ups in code

The decisions above that need a change to code or tests which has not been made. The contracts
change no code. Each item names the file and what is needed. Nothing here is implemented by the
branch that carries this file.

| Decision | Where | What is needed |
| --- | --- | --- |
| I04 Q5 | pull request #1019 (`lane/runtime/hardening`, commit `fa55223d`): `compiler/native.cap`, `lib/native/rt.cap`, `tests/native/heap_limits.cap`, `heap_limits_idle.cap` | Land it. Until then `main` reports the CWE-400 quota message after the address space refused the limit. It adds a run-time word, so I06's figure of 4,984 for the fixed data area (G12, F14) must be re-read afterwards. |
| I04 Q7 | `verification/ccam_heap.cap` (the arena-identity check, lines 576–591 at `70d66f35`); `verification/ccam_heap_cross_arena.cap`; the cross-arena stanzas of `tests/run.sh` | A reference from another arena returns a trap of the memory profile, not a CWE-639 stop through a policy grant. This changes an expected output, so it is the point of its own pull request. Vector M19. |
| I05 Q2 (condition of freezing I05) | `compiler/checker.cap` (`workspace_open`, `workspace_read_file`, `workspace_close`); `runtime/capstan_rt.h` (`cap_workspace_*`); `bootstrap/capstan0.py`; `docs/SPEC.md`; the users of `workspace_*` | Replace the integer descriptor with an opaque handle, or retire the builtins in favour of `Directory`. No branch does this yet. Vector M08. |
| I05 Q3 (condition of freezing I05) | `compiler/checker.cap` (the type of `args()`), both runtimes, `bootstrap/capstan0.py`, `docs/SPEC.md`, every caller of `args()`; issue #989 | `args()` returns tainted text. Waits on the paths and S4 design. Vector M17. |
| I05 Q4 | the new code generator (`lane/native/codegen-speed`, `compiler/native.cap`); `compiler/codegen.cap` and `runtime/capstan_rt.h` for the C backend; `lib/native/rt.cap` | W3: emitted code makes no copy of secret bytes in a stack slot or register that outlives the operation, or overwrites it. W2 on the native backend: the working buffers of comparison, hashing and key derivation are wiped. Vectors M12 and M13. |
| I06 Q3 | `tools/native_check.cap` | Extend the validator of record to layout S (today only the Python test function `valid_direct_image` checks it). |
| I06 Q4 | `compiler/native.cap` (the emitter); `tools/native_check.cap` | The emitter enforces the ceilings (268,435,456 bytes, 10,000,000 safepoints, 65,536 references, 1,000,000 roots, 65,536 frame entries) before it writes. The validator gets a work bound (G11), and its checks G01–G04, G09 and G12 are added. |
| I06 Q5 | a new instruction-level validator, in `tools/native_check.cap` or beside it | Decode the code from the entry and every label, accept only the encodings the final emitter uses, and check every control transfer. Written against the final code shape, with the re-proof of theorems 4 to 6. Checks C17, C23 and C24 are rewritten for that shape at the same time. |
| I06 Q6 | `compiler/main.cap` (`recorded_name`, line 280) | `capstanc native` refuses, or maps, an absolute path with no matching `--path-prefix-map`. |
| I07 Q2 | `verification/artifacts/a871/EVIDENCE.json`; `tools/artifact_evidence.py`; `tests/unit/artifact_evidence_record.py` | The record gains `schema`, `profile` (the frozen I06 contract file's digest and the layout's name), `budget` (always stated, never `none`), `statement`, `checker` and `validator`; the validator checks them and reports the five results distinctly. |
| I07 Q3 | the same three files | Domain-separated, framed digests. The tags and the framing encoding must first be written into I07 §3.4; the contract states the rule and not yet the encoding. Done with the re-pin for the new code shape. |
| I07 Q4 | `tools/artifact_evidence.py`; `tests/run.sh` (the #871 theorem in the HOL shard); `tests/hol_replay_budget.py` | Enforce 1 MiB, 4,096 fields and 8 levels on the record, and 40 minutes and 6 GB on the theorem's proof, with a deadline on the build and the model evaluation. |
| I07 Q5 | `tests/run.sh` (the independent replay); `lib/hol/replay.cap`; `docs/architecture/KEY-THEOREMS.md` | Replay the #871 theorem with the independent checker and list its statement in the key-theorem manifest. The replay checker has soundness fixes in progress (9 December). |
| I07 Q7 | the nightly `--full` run and `.github/workflows/release.yml`; later the merge train | Run `tools/artifact_evidence.py` nightly and at release until the code shape is final, then on every train. Nothing calls it today. |
| I03 Q5 | `verification/ccam_native_x64.cap` (lines 486–487); `tests/run.sh` | Not now. When the assembler-backed profile next changes, renumber its output-limit status so that 76 has one meaning. |

Also to be done in documents, by the docs lane, as the contracts' findings ask:
`research/native-bootstrap/NATIVE-RESULT-ABI.md` (the zero-sentinel prose, I03 F08);
`docs/architecture/CCAM-NATIVE-BACKEND.md` (status 74, I03 F10);
`docs/architecture/CCAM-MEMORY-EXTENSION.md` (§6.3 fault order and §6.1, §7 and §12 on
`allocation_failed`, I04 F01 and F06e); `docs/SPEC.md` "Memory and limits" (the secret-memory
sentence, I05 F08a); the header comment of `tools/native_check.cap` (I06 F13); the stale text in
`verification/artifacts/a871/EVIDENCE.json` (I07 F13).
