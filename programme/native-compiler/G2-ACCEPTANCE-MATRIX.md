# G2 acceptance matrix: the scalar evaluator

- **Status:** proposed, 27 December 2026, by Claude (G1/G2 readiness session). It accepts nothing.
  It is prepared for independent review; `G2-REVIEW-PACKET.md` says what to review and how.
- **Result: G2 cannot pass on this commit.** The CCAM JSON decoder does not exist,
  seven named blockers are open, and the candidate holds no proof that connects the evaluator's own
  code to a Lean model. One now exists outside it, unmerged, with limits (§6, "P2 and P3, proved outside
  the candidate").
  What exists is tested and passes.
- **Candidate:** `fa12dbf56aca3610e3a0a563033eb1d153fa8116`, tree
  `95f8b82c6a715e8d0b7bd6493cfc21bcfe72f8dd` (train 6). `8625c4983362c9fdf37dd0455b4183fb7ee4b626`,
  its merge into `main`, has the same tree; `main` has since moved on (§9). David chose it on 27 December 2026 (§9).
- **Later work:** §4 and §5 say what has been written since, on 28 December 2026, in pull requests that are
  not merged. The rest of this matrix is the candidate as it was.
- Line numbers are those of that tree.

## 1. What "G2" means here

Two documents define a gate called G2, and they differ:

| Document | G2 |
|---|---|
| `VERIFICATION-PLAN.md` (CAP-004), this programme's plan | "scalar evaluator: closed decoding, exact arithmetic, calls, bounded execution, Lean correspondence" |
| `docs/programme/STAGE-GATES.md`, the general gates | "Implemented": G1 passed; code integrated on a review branch; focused tests; no unreviewed generated artefacts; documented operational behaviour |

This matrix uses CAP-004's definition, plus the blockers that David's decisions G1-C2, G1-C7, G1-C8
and G1-C10 attach to the gate, with STAGE-GATES as the minimum checklist. **David should confirm
this reading.** He has decided the scope of §5 (28 December 2026): everything that the contracts list. (The decision ids "G2-n" in the CCAM v0.2-M documents are a third, unrelated use.)

The contracts and CAP-004 put native outcomes in G3. Native evidence is mentioned only where it helps.

Status words: **TESTED, proof owed** means that code and passing tests exist and the correspondence
proof does not. **MISSING** means that there is nothing to test.

## 2. The five parts of the gate

| Part of CAP-004's G2 | State | Why |
|---|---|---|
| Closed decoding | **Not met** | No decoder exists (R02.01) |
| Exact arithmetic | Tested | R03.01 to R03.06. Unproved for the evaluator's code |
| Calls | Tested in memory | R02.04, R03.08, R03.09, R05.02. Names in the document need the decoder |
| Bounded execution | Tested | R05.01, R05.02. The external deadline is missing (blocker B4) |
| Lean correspondence | **Not met** | The candidate's Lean theorems are about models; none mentions the Capstan source. Unmerged #1399 has some that do, for the evaluator's step, its validator and the creation of its machine (§6) |

| STAGE-GATES minimum | State |
|---|---|
| G1 passed | David signed on 28 December 2026 (`G1-DECISION-RECORD.md` §4a). **Met** once the pull request that holds this matrix merges |
| Code integrated, focused tests | Met for the code that exists; **not met** for the decoder and the blockers |
| No unreviewed generated artefacts | Not assessed as a whole. `SFVectors.lean` and the SF fixtures are generated, and their generator's check passes |
| Documented operational behaviour | Met by `CCAM.md` and I02 to I05 for the code that exists |

## 3. Requirements

Identifiers are those of `A01-SCALAR-TRACEABILITY.md`. Code and test files are in `verification/`;
Lean files are in `verification/lean/CapstanVerification/`; numbers are lines. "Fuzz" is
`tests/native/ccam_fuzz.py`, which compares the evaluator with the general native backend.

| Requirement | What it asks | Implementation | Tests | Lean declarations (about the model) | Status | Still owed |
|---|---|---|---|---|---|---|
| R02.01 | Exact signed 64-bit JSON decoding; duplicate and unknown fields refused | none: no decoder for CCAM JSON exists. The contract is I02 and `CCAM-JSON-DECODER.md` | none | none | **MISSING** | Decoder, its vectors, and a proof that it is closed |
| R02.02 | Typed register indices; instruction schemas checked before running | `ccam_core.cap`: `ccam_validate_single_frame` 1399; `ccam_calls.cap`: `ccam_validate_multi_function` 242 | `ccam_core.cap` 262, 326, 347, 1143, 1637, 1750, 1851; `ccam_calls.cap` 1052, 1079, 1101, 1154, 1398, 1425, 1449; SF-015, SF-016 | `ProgramValidator.lean`: `validateFunctionInstr_rejects_return_mismatch` 151, `validateSingleFrameProgram_entry_sound` 198; `SFVectors.lean`: SF-015, SF-016 | TESTED, proof owed | That the Capstan validator and the Lean validator accept the same programs |
| R02.03 | A reachable fall-through is refused; an unreachable last instruction that does not end is allowed | `ccam_core.cap`: `ccam_validate_single_frame` 1399; `ccam_calls.cap`: `ccam_validate_function_control_flow` 114 | `ccam_core.cap` 1772, 1797, 1828, 1919; SF-017 to SF-019 | `ProgramValidator.lean`: `finiteProgram_final_terminal` 216, `finiteProgram_targets_bounded` 255; `SFVectors.lean`: SF-017, SF-018, SF-019. The Lean profile is stricter: it refuses SF-019 | TESTED, proof owed | Reachability invariant; the rule as CCAM.md states it, not the stricter profile |
| R02.04 | Calls name a function and match its signature | `ccam_calls.cap`: `ccam_validate_call_sites` 163, `ccam_validate_multi_function` 242 | `ccam_calls.cap` 1019, 1154, 1449 | `MultiFunction.lean`: `enterTypedFunction_signature` 142; `IntegratedMachine.lean`: `typedCallArgumentsWellTyped` 86 | TESTED in memory; part MISSING | The mapping from names in the document to the call table belongs to the missing decoder |
| R03.01 | Addition traps on overflow | `ccam_core.cap`: `ccam_add` 16, `ccam_machine_step` 556 | `ccam_core.cap` 82, 1268; SF-001, SF-002; fuzz | `Core.lean`: `checkedAdd_sound` 130; `SFVectors.lean`: SF-001, SF-002 | TESTED, proof owed | That `ccam_add` computes the Lean `checkedAdd` for every operand |
| R03.02 | Subtraction and multiplication trap on overflow | `ccam_core.cap`: `ccam_sub` 26, `ccam_mul` 36 | `ccam_core.cap` 87, 97, 103, 1056, 1225; SF-021 to SF-023; fuzz | `Core.lean`: `checkedSub_sound` 321, `checkedMul_sound` 325; `SFVectors.lean`: SF-021, SF-022, SF-023 | TESTED, proof owed | As R03.01 |
| R03.03 | INT64_MIN / -1 traps | `ccam_core.cap`: `ccam_div` 61 | `ccam_core.cap` 92, 110, 1296; SF-003; fuzz | `Core.lean`: `checkedDiv_min_neg_one_traps` 417, `checkedDiv_sound` 427; `SFVectors.lean`: SF-003 | TESTED, proof owed | As R03.01. The HOL model of CCAM leaves division out |
| R03.04 | INT64_MIN % -1 is 0 | `ccam_core.cap`: `ccam_rem` 71 | `ccam_core.cap` 115, 126, 1885; SF-004; fuzz | `Core.lean`: `checkedRem_min_neg_one_zero` 421, `checkedRem_sound` 437; `SFVectors.lean`: SF-004 | TESTED, proof owed | As R03.03 |
| R03.05 | A zero divisor traps | `ccam_core.cap`: `ccam_div` 61, `ccam_rem` 71 | `ccam_core.cap` 341, 903; SF-005 (division only); fuzz | `Core.lean`: `checkedDiv_zero_traps` 409, `checkedRem_zero_traps` 413; `SFVectors.lean`: SF-005 | TESTED, proof owed | As R03.03. No SF vector for remainder by zero |
| R03.06 | The exact integer result is kept | `ccam_core.cap`: `ccam_machine_step` 556 | `ccam_core.cap` 850; `ccam_lowering.cap` 1183; SF-001. Native: `tests/unit/native_direct_elf.py` `expected_value` 287 (full-width values; G3) | `SFVectors.lean`: SF-001 | TESTED, proof owed | Evaluator result to I03 record is a G3 relation |
| R03.07 | Uninitialised reads trap; destinations are typed | `ccam_core.cap`: `ccam_register_read_int` 208, `ccam_register_read_bool` 222, `ccam_register_write_int` 236, `ccam_register_write_bool` 249 | `ccam_core.cap` 262, 326, 1130, 1143; `ccam_initial_state_tests.cap` 4, 29; SF-011 | `NativeRegisterBridge.lean`: `nativeRegisterReadInt_corresponds` 128, `nativeRegisterReadBool_corresponds` 165, `nativeRegisterWriteIntChecked_corresponds` 278, `nativeRegisterWriteBoolChecked_corresponds` 322; `SFVectors.lean`: SF-011 | TESTED, proof owed | The Lean mirrors were written by hand; nothing shows that they match the Capstan source |
| R03.08 | Call arguments are read left to right, then depth is checked | `ccam_calls.cap`: `ccam_call_machine_step` 546 | `ccam_calls.cap` 804, 926; `ccam_direct_elf_tests.cap` 100 (native; G3) | `IntegratedMachine.lean`: `enterTypedCall_increases_depth` 147, `enterTypedCall_preserves_continuation` 175 | TESTED, proof owed | The order against competing traps is tested, not stated in Lean on the candidate |
| R03.09 | A return pops and writes in one step, or changes nothing | `ccam_calls.cap`: `ccam_call_machine_step` 546 | `ccam_calls.cap` 804, 880, 1185, 1242 | `MultiFrame.lean`: `commitTypedReturnToCaller_preserves_well_typed` 125, `commitTypedVoidReturnToCaller_preserves_well_typed` 169, `commitTypedReturnOnStack_decreases_depth` 247; `MultiFunction.lean`: `return_write_preserves_caller_well_typed` 188 | TESTED, proof owed | As R03.07 |
| R03.10 | The reason of an explicit trap is kept | `ccam_core.cap`: `ccam_machine_step` 556; `ccam_calls.cap`: `ccam_call_machine_trap` 510 | `ccam_core.cap` 1074, 1686; `ccam_calls.cap` 1793 | `ExplicitTrap.lean`: `explicitTrap_preserves_detail` 65, `explicitTrap_dispatch_consumes_one` 73 | TESTED, proof owed | The SF profile leaves this opcode out (SF-X01) |
| R05.01 | An instruction that traps counts as a step; the limit stops before the next instruction | `ccam_core.cap`: `ccam_machine_step` 556 | `ccam_core.cap` 834, 903, 931, 1187; `ccam_direct_elf_tests.cap` 74; SF-012 to SF-014 | `Machine.lean`: `consumeStep_exhausted_traps` 115, `budgetedMachineStep_consumes_one` 525, `budgetedMachineStep_exhausted_before_instruction` 544; `NativeMachineBridge.lean`: `nativeStepAdmission_corresponds` 120; `SFVectors.lean`: SF-012, SF-013, SF-014 | TESTED, proof owed | Step-for-step equality of the evaluator and the model at 0, N-1, N and N+1 |
| R05.02 | Call depth counts the entry frame | `ccam_calls.cap`: `ccam_call_machine_create` 500, `ccam_call_machine_step` 546 | `ccam_calls.cap` 926, 970, 1130, 1307 | `Machine.lean`: `pushCallFrame_within_limit` 180, `pushCallFrame_exhausted_traps` 254; `MultiFrame.lean`: `pushTypedMultiFrame_exhausted` 211 | TESTED, proof owed | The state left behind when the limit is reached |
| R01.01 | Checked scalar source is lowered, always the same way | `ccam_lowering.cap`: `ccam_lower_checked_program` 865, `ccam_lower_expression` 512, `ccam_lower_statement` 683 | `ccam_lowering.cap` 1057, 1088, 1117, 1150, 1183, 1235, 1268, 1310, 1343, 1376, 1409, 1442, 1541, 1655, 1690, 1724, 1758; fuzz; `tests/unit/native_direct_elf.py` 434 (one program built twice, same image) | none in Lean. HOL `lib/hol/ccam_lower.cap` proves integer `+`, `-` and `*` expressions of `cap_sem` | TESTED, proof owed | Statements, calls, booleans, division and remainder; that the Capstan lowering is the function proved. Determinism is tested on one program only, by its image |

The evaluator's source is compared with Lean by shared vectors only. The SF vectors SF-001 to
SF-019 and SF-021 to SF-023 run in the Capstan evaluator; SF-020 is checked in Lean only.

**Front-end requirements that the scalar slice also uses.** A01 lists these outside the scalar core.
Their implementation is the production checker, `compiler/checker.cap`, and the I01 contract maps
their vectors (§7 there). None has a Lean declaration.

| Requirement | Evidence | Gap |
|---|---|---|
| R01.02 bounded source, R01.07 nesting, R01.19 diagnostics | import-graph budget tests | no vector at the nesting limit or at the diagnostic limit (50 and 51) |
| R01.09 binding, R01.10 types, R01.14 deterministic lowering | `ccam_lowering.cap` 1057, 1291, 1758 | the checked snapshot does not exist (B2) |
| R01.15 control flow and order, R01.16 calls | `ccam_lowering.cap` 1117, 1150, 1343, 1376, 1541, 1655, 1690, 1724 | no vector for nested `for` loops with `break` and `continue` |
| R01.17 unsupported constructs refused | `ccam_lowering.cap` 1268, 1622 | literal `print` passes the scalar profile on the assembler route (I01 finding 5) |

## 4. Blockers that David's decisions attach to G2

The state is that of the candidate. The last column is work since then, on 28 December 2026. **None of it
is merged**, so none of it counts for this candidate: G2 will need a new candidate commit, which David
chooses, once it is on `main`.

| No. | Blocker | Decision | Contract | State at the candidate | Since then |
|---|---|---|---|---|---|
| B1 | The CCAM JSON decoder, with I02's admission ceilings | G1-C8 (X10; also the decoder vectors of X01 and X02) | I02 | **Missing.** No code, no vectors | **Written**, #1472: `verification/ccam_decode.cap`, 207 named and 6,750 generated documents against a second decoder. Not proved (P1) |
| B2 | The immutable checked snapshot, which only the checker can construct | G1-C2, G1-C8 (X09) | I01 | **Missing.** The lowering checks the tree again in part | Written and tested locally, not pushed. It needs fields that only their own file can write, #1434, on `main` first |
| B3 | Binding by digest of source, imports, profile, budget and checker | G1-C8 (X12) | I01, I06, I07 | **Missing** for these. Artifacts and sources are bound | **Written** for the CCAM direct route, #1472: `docs/architecture/CCAM-BINDING.md` fixes the tags and the framing that I07 §3.4 leaves open. The checked program is bound by its inputs until B2 exists. The #871 record (layout P) does not use it yet |
| B4 | Implemented ceilings and an external deadline | G1-C8 (X10) | I01, I03, I04, I05, I06, I07 | **Partly.** The evaluator, layout S's emitter and the import graph have ceilings. The launcher's deadline and the image validator's work bound are missing | **Written**, #1472: the launcher's deadline, the image validator's work bound, the production emitter's ceilings. The vectors of I01 §5 at the exact limit through the scalar profile are still missing |
| B5 | The launcher's descriptors against the record's descriptor 3 | G1-C5, G1-C8 (X07) | I03, I05 | **Missing.** No launcher for the record exists | **Written**, #1472: `bin/capstan-record`; `bin/capstan-launch` leaves descriptor 3 alone |
| B6 | The heap guarantee related to the native heap limit | G1-C10, G1-C15 | I04 | **Missing.** No relation is written | **Written**, in the pull request that holds this matrix: `HEAP-GUARANTEE.md`, `tests/gc/heap_guarantee.py`, I04 §4.5. G1's final review accepts the formula as a specification (`G1-DECISION-RECORD.md` §5b). The three points that review asked for (that `L`, `B` and `s` are exactly the allocator's blocks; the 4,096-byte coalescing rule through every collection and allocation path; that alignment, reservation and the allocator's boundaries support the last step) are **argued** in `HEAP-GUARANTEE.md` §2a and checked in the running allocator by the test. **Still blocking:** an independent reviewer has not read that |
| B7 | The #871 record and theorem pinned again, and a check on every pull request | G1-C7, G1-C8 | I07 | **Missing.** `tools/artifact_evidence.py` refuses the record with 11 errors, and nothing calls it | **Written**, #1399 at `22f1afb1`. I07 v0.1.0 also wants a position-independent image, which the emitter does not make, so the record cannot be fully accepted before that changes. Once merged, a change to `compiler/native.cap` or `lib/native/rt.cap` needs the record written and its theorem proved again |

## 5. Contract vectors that do not exist

**Decided by David, 28 December 2026:** G2 covers everything that the contracts list, not only what the
scalar slice can reach. So G2 also waits for memory, files and finished executables, and every vector
below belongs to it.

"Written" means in the open pull request named, tested there, and not merged. The last column proposes who
does the rest; it assigns nobody. "This work" is the G1/G2 readiness session.

| Contract | Missing at the candidate | Written since | Still missing | Proposed to |
|---|---|---|---|---|
| I01 (§7) | nesting 1,000 and 1,001; diagnostics 50 and 51; **snapshot integrity**; nested loops with `for`; every vector run through the scalar profile; constructs refused by the profile (partly there) | all but snapshot integrity, #1472 (`tests/unit/ccam_scalar_vectors.py`) | **snapshot integrity**: written, waits for private struct fields (#1434) | this work, with B2 |
| I02 (§7) | **numbers accepted, numbers refused, indices, objects and strings, ceilings, failure priority, isolation** | all, #1472 (B1), with the execution of several frames: 60 random programs and the scalar source vectors, each image's record against the decoded document in the reference machine (`tests/unit/ccam_scalar_vectors.py`) | none | done, once merged |
| I03 (§9) | M01 to M16, **M17**, M18 | M01 to M09, M13 to **M17**, M18, #1472 (B5 and the scalar source vectors) | M10 to M12: they need the producer with bounded retry, which v0.1.0 does not require | this work |
| I04 (§9) | M01 to M10, **M11, M12**, M15, M16, **M17, M18**, M19. (M13 exists; M14 partly) | none | all. M01 to M09 need a machine that runs memory instructions | the CCAM work (#1398) for M01 to M11 and M19; the runtime for M12 and M14 to M18 |
| I05 (§9) | **M01 to M07, M09, M10, M11 to M15**, M16, M18, M19, M20. (M11 partly) | M10, #1472 (B5) | the rest. M16 and M18 need features that do not exist: sessions as entry points, and levels | the CCAM work for M09, M19 and M20; the runtime and Seachest for M01 to M07 and M11 to M15; M16 and M18 need a decision about their feature first |
| I06 (§9) | N01 to N15, N17 to N26, N28, N29. (N27 partly; N16 closed by train 4) | N01 to N05 and N07 to N14, #1472, with finding F03 and the validator's gaps G01 to G04 and G09 closed: `tests/native/check_image.py` (N07 to N14), `tests/native/rel32_boundaries.py` (N03, on the compiler's own image, layout P), `tests/native/rel32_fixups.cap` (N02), and the tests of the linker, the ELF writer and the direct backend (N01, N05, N04). No program can reach N05's 1,048,752 bytes: the profile's own limits keep every image below half of it, so the exact ceiling is tested on the ELF writer | the rest: N06, N15, N19 and N27, and the ones that wait. N17, N18, N20 to N26, N28 and N29 need position-independent output | the emitter and `tools/native_check.cap`: the Lean work and this work, after the emitter goes through CCAM (migration plan, step 3) |
| I07 (§10) | M01 to M07, M10 to M19. (M08 partly; M09 does not apply) | M19, #1399 (B7). M03 to M05 for the CCAM direct route's record only, #1472 (B3) | the rest, for the #871 record | the Lean work |

This is the strictest reading, and its cost is time: position-independent output, a machine with memory
instructions, and effects all come before G2 instead of after it.

## 6. Proofs still owed

| No. | Obligation | What exists on the candidate | Unmerged work |
|---|---|---|---|
| P1 | The decoder accepts exactly I02's documents, and stops | nothing | none |
| P2 | `ccam_core.cap` and `ccam_calls.cap` refine the machine model | Lean models, and hand-written mirrors (`RuntimeBridge.lean`, `NativeRegisterBridge.lean`, `InitialStateBridge.lean`, `NativeMachineBridge.lean`). **No theorem links the mirrors to the Capstan source** | #1399 at `256831fd`: proved from the caller's records to the outcome, for every program that the validator accepts. Limits below |
| P3 | The Capstan validator accepts only programs that are well formed in the model | `ProgramValidator.lean`, about a Lean validator with a stricter profile | #1399 at `256831fd`: `validator_sound`, about the Capstan validator's own source. Limits below |
| P4 | Several frames: a call, a return and a trap as one machine | parts, in `IntegratedMachine.lean`, `MultiFrame.lean` and `MultiFunction.lean` | #1399 has its own CCAM model with calls |
| P5 | Checked source to CCAM | HOL `lib/hol/ccam_lower.cap`: integer `+`, `-`, `*` | #1402 (HOL): comparisons, statements and functions of one frame; no calls, division or remainder |
| P6 | The Capstan lowering is the function that P5 proves | by reading only | none |
| P7 | HOL's CCAM model and Lean's agree | by reading only | none |
| P8 | Division and remainder in the HOL model | left out: the opcodes stop the model | none |

HOL is the project's proof of record and Lean is the second, independent one (decision D4).

**Unmerged proofs are not evidence for this candidate.** #1399 (Lean) proves a compiler from CCAM v0.1
to x86-64, which is G3 material: it is about a compiler written in Lean, and the emitter
`ccam_native_x64.cap` is tested equal to it, not proved equal. Its CCAM model is separate from
`Machine.lean`. A theorem on the same branch relates the two for one function without calls (below); beyond
that, their results must not be added together. #1402 was
last checked before train 6.

**P2 and P3, proved outside the candidate.** Commit `256831fd0d45f4ee976c2bc81a3e62565c30ff7d` of draft
#1399, based on train 6, has theorems about the source of the evaluator, exported as syntax trees from
`ccam_core.cap` (blob `a929d58b`) and `ccam_calls.cap` (blob `a3a80966`). Both files are the same on the
candidate. The model is the one in `Compiler/Ccam.lean`.

| Theorem | What it says |
|---|---|
| `call_machine_step_refines`, `evaluator_refines` | One call of `ccam_call_machine_step`, and a whole run, does what the model does |
| `validator_sound` (P3) | If `ccam_validate_multi_function` returns and accepts, the program is valid by `CCAM.md` §3.1 |
| `create_sound` | If `ccam_call_machine_create` returns and accepts, the program is valid and the machine stands for the model's first state |
| `evaluator_sound` (P2 and P3 together) | If creation returns and accepts, the run ends with the model's outcome. Validity is a conclusion here, not an assumption |
| `step_same`, `runs_same`, `evaluator_follows_machine` | For an accepted program whose entry function makes no call, the evaluator's run also ends as `Machine.lean`, the candidate's own model, says |

Its `docs/architecture/LEAN-EVALUATOR-PROOF.md` maps the run theorems to R03.01 to R03.10, R05.01 and
R05.02. `validator_sound` bears on the in-memory part of R02.02 to R02.04. What they do not give:

- **"If it returns."** Nothing shows that the validator or the creation of the machine always returns,
  or never stops on a runtime check.
- **One direction only.** That every valid program within the limits is accepted, and which error a
  refused program gets, is tested, not proved.
- **`EMIT_BYTES` is excluded.** The validator accepts this instruction and CCAM v0.1 does not have it, so
  a program that uses it is accepted by the code and is outside the theorems.
- **They start from well-typed records in memory.** The JSON decoder (P1), which would make those records
  from a document, does not exist. Memory operations are outside v0.1.
- **They trust** the compiler's lexer and parser, the exporter, the meaning that `Source/Lang.lean` gives
  to Capstan, the compiler and runtime, and Lean's kernel. Running out of memory or stack is left out.
- **They are about a second model, linked to the candidate's only in part.** The Lean column of §3 cites
  `Machine.lean`, `MultiFrame.lean`, `IntegratedMachine.lean` and others. The link is to `Machine.lean`
  alone, for an entry function with no call whose last instruction does not go on to the next, even where
  it cannot be reached. The reason string of an explicit trap is not compared. The candidate's models of
  calls are not linked.
- **R03.06** is covered inside the evaluator only.

Checked here on 27 December 2026 at that commit: `lake build --wfail` passed; the axiom audit lists only
`propext`, `Classical.choice` and `Quot.sound`; a search of its `Source` and `Compiler` directories found
no `sorry`, `admit`, added axiom or `native_decide`. At its parent commit `26b2c8ee`, from which the
evaluator, the exporter and the test script are unchanged: the exported trees match the source, and four
deliberate changes to the evaluator were each noticed; Lean's reading and Capstan agreed on 64 programs,
and on the validator's answer for 120 programs with a fault. GitHub's checks had not finished. No status in §3 changes: the proofs are unmerged and no independent person has reviewed them.

**What the Lean on the candidate rests on.** `lake build` passes with warnings as errors, and the
axiom audit reports only `propext`, `Classical.choice` and `Quot.sound`. There is no `sorry`,
`admit`, added axiom or `native_decide` in `verification/lean`.

## 7. Behaviour that no test covers

1. Anything that starts from CCAM JSON bytes: malformed numbers, duplicate fields, limits, and which
   error is reported first.
2. A checked tree changed between checking and lowering, beyond what the lowering checks again.
3. Remainder by zero as a shared Capstan and Lean vector (it has a Capstan test, and the fuzz reaches it).
4. Programs that run out of steps: the fuzz skips them, so evaluator and native code are compared
   on that boundary only by the direct-executable tests.
5. Competing faults beyond the listed cases: for example a bad second argument at the depth limit.
6. The scalar profile itself: no test runs I01's vectors through it.
7. Determinism of the lowering, beyond one program built twice and compared as an image.
8. Two features outside the SF profile, explicit traps and calls, have no vector shared with Lean.

## 8. Suites run on the candidate

**By GitHub, on `fa12dbf5`:** the full run
[51880414391](https://github.com/DavidFernee/Capstan/actions/runs/51880414391) passed (3,037 on each
Linux compiler, 2,921 on macOS, 0 failed), as did Formal verification
[51880404607](https://github.com/DavidFernee/Capstan/actions/runs/51880404607). It includes 20,000 fuzz
programs, 11,987 of which trap, and the HOL proofs with their independent replay. Its limits are in
`G1-BUILD-READINESS.md`, "Runs after the split".

**Here, on `8625c498` (the same tree), 27 December 2026,** on Linux x86-64, after a clean build that
reached its fixed point:

| Suite | Result |
|---|---|
| `ccam_core.cap` with its tests | 52 passed |
| `ccam_calls.cap` with the initial-state tests | 104 passed |
| `ccam_lowering.cap` | 132 passed |
| `ccam_direct_elf_tests.cap` | 122 passed |
| `ccam_native_x64.cap`, relocation fix-ups, encoding | passed |
| SF vectors: generator check, schema, and runner | passed |
| CCAM memory, heap and collector models | passed |
| HOL `ccam_tests.cap`, `ccam_lower_tests.cap` | passed |
| Lean: build and axiom audit | passed |
| Fuzz: evaluator against native, three new seeds | 1,020 programs agree (596 trap; 57 skipped); a deliberately wrong evaluator is caught |
| Import-graph budget, shard coverage, evidence record | passed |
| `tests/unit/ccam_startup_verify.py` | passed |
| `tests/unit/native_direct_elf.py` | 20 direct programs and 26 reference vectors passed (20 minutes) |
| `tools/artifact_evidence.py` on the #871 record | **refused, 11 errors**: the known state (B7) |
| `scripts/assurance-validate.py` | could not run here: this copy of the repository lacks the older history it checks. It passed on GitHub on this commit |

The counts include the tests of the modules each command loads, so they must not be added up. The Lean
kernel replay was not repeated here; GitHub ran it. No full run was started for this matrix.

## 9. Gate record

| Condition | Decision | Name | Date |
|---|---|---|---|
| Candidate commit and tree | train 6, `fa12dbf5`, tree `95f8b82c` | David | 27 December 2026 |
| Scope of §5 | G2 covers everything that the contracts list | David (decision card) | 28 December 2026 |
| Definition of G2 (§1) | | David: ______ | |
| G1 accepted | | David: ______ | |
| Independent review of this matrix | | Reviewer: ______ | |
| G2 result | | David: ______ | |

Concurrency (#1355) merged on 27 December 2026 as `828a6848`, after the candidate was chosen. It changes
the checker, the parser, both code generators and the runtimes. It leaves unchanged the evaluator, the
lowering, the direct and x86-64 emitters, `CCAM.md`, the JSON schema, the Lean package and the values of
the I01 §5 ceilings in `compiler/ast.cap`. The candidate is a commit, so it does not move, and the line numbers here are the candidate's. No
suite in §8 was run on `828a6848` for this matrix; choosing that commit or a later one needs this matrix
to be checked again.
