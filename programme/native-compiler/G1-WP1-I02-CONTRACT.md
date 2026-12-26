# G1 WP1: interface I02, the scalar CCAM program document, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, re-grounded for the G1 close on 23 December 2026, awaiting
  acknowledgement by David or an outside reviewer he engages. Prepared 6 December 2026 under the G1
  action plan (#883). It becomes frozen when the acknowledgements in §9 are recorded (decision Q1
  of 9 December 2026, `G1-OPEN-DECISIONS-PROPOSED.md`); until then nothing here is normative. Still
  unmet: the acknowledgements, and the conditions of `G1-DECISION-RECORD.md` §6. Which record of
  the freeze stands is settled: I02 v0.1.0 was a freeze candidate when #884 merged, not frozen,
  and it freezes with the G1 decision record (`G1-DECISION-RECORD.md`) once the acknowledgements
  of §9 are recorded [G1-C1, David, 23 December 2026].
- **Author:** Claude (native-path lead session).
- **Interface:** I02, CCAM program bytes to the immutable validated typed program
  (`docs/architecture/CCAM.md` §§2–3, `CCAM-JSON-DECODER.md`, `ccam-v0.1.schema.json`). It replaces the
  candidate reconciliation `G1-B02-CONTRACT-RECONCILIATION.md`.
- **Producer:** CCAM. **Consumers:** Formal (the proof of record), Native (the backend), Frontend (as
  the producer of CCAM documents).

## 1. Version and identity

This contract is **I02 v0.1.0**. It describes CCAM v0.1 exactly, adds nothing to the instruction
set, and binds:

- `docs/architecture/CCAM.md` §§2–3, 5–7 and 10 at the commit that freezes this contract;
- `docs/architecture/ccam-v0.1.schema.json` at the same commit, as the closed shape of every object;
- `CCAM-JSON-DECODER.md` §§1–2 and 4–8, with the one change in §3 below.

A later change to any bound clause, ceiling or diagnostic category is a new I02 version.

## 2. Inputs and outputs

- **Input:** a byte string, untrusted, together with the evaluator configuration `maxSteps` and
  `maxDepth`, which is not part of the document (CCAM.md §2.1, §5).
- **Output:** exactly one of the following:
  - `Accept(P)`: `P` is the immutable typed program satisfying every structural and whole-program rule
    of CCAM.md §§2–3;
  - `Reject(category, offset)`: one category from §5's closed list, and the byte offset of the first
    offending byte, or none for aggregate limits.
- **Isolation:** a rejected document exposes no partial program and constructs no frame. Validation
  errors are never machine traps, and machine traps are never validation errors.

## 3. Numbers (decision D-G1-1)

David decided on 6 December 2026 to keep CCAM v0.1's mathematical reading. A JSON number in an
integer field is admitted exactly when its **mathematical value** is an integer in the field's range,
whatever its spelling. So `1.0`, `1e0` and `100e-2` are 1, and `-0`, `-0.0` and `0e999999` are 0.

This **supersedes** the lexical rule in `CCAM-JSON-DECODER.md` §3 ("1.0 and 1e0 are rejected") for
v0.1. A strict lexical profile is allowed only as a separately versioned profile. The docs lane
amended the decoder document to match on 7 December 2026 (97c05b6a; `CCAM-JSON-DECODER.md` lines
58–60).

The value is computed exactly, never through floating point, and in work bounded by the token's length:

1. Recognise the full JSON number grammar. Leading `+`, illegal leading zeros, and missing fraction or
   exponent digits are grammar errors.
2. Keep the significand's digits and the decimal scale. If every digit is zero, the value is 0 whatever
   the exponent.
3. Otherwise, before converting the exponent, compare its magnitude with a bound derived from the token
   length and the 19-digit signed-64 limit. A value whose integer part needs more than 19 digits is a
   range error. A nonzero value with a nonzero fractional part is a nonintegral error.
4. Accumulate at most 19 digits with checked arithmetic; trailing zeros come from the exponent.

A numeric token is at most **4,096 bytes**; a longer one is `token_limit_exceeded`. This ceiling is
new in this freeze. It bounds steps 1–4, since the exponent's digits are within the token.

Index fields (register, instruction) use the same rule within `0..2^63-1`, then the field's finite
bound (CCAM.md §2).

## 4. Admission ceilings

The ceilings proposed in `CCAM-JSON-DECODER.md` §4 become **normative for I02 v0.1.0**, unchanged,
plus the numeric token ceiling from §3:

| Resource | Maximum |
| --- | ---: |
| Encoded document | 16 MiB |
| Container nesting depth | 64 |
| Decoded bytes in one JSON string | 1 MiB |
| Object members | 16 |
| Elements in one JSON array | 1,048,576 |
| Total tokens | 1,048,576 |
| Bytes in one numeric token | 4,096 |
| Functions | 4,096 |
| Function-name bytes | 1,024 |
| Aggregate function-name bytes | 256 KiB |
| Total registers | 262,144 |
| Total call arguments | 262,144 |
| Total instructions | 1,048,576 |

Each ceiling is checked with overflow-safe arithmetic before the storage it bounds grows. A declared
size is never reserved in advance. The single-frame validator's narrower slice limits (4,096 registers
and 65,536 instructions per function; CCAM.md §6) remain in force for that slice, and the tighter
limit applies.

## 5. Failure priority and diagnostics

Rejection follows `CCAM-JSON-DECODER.md` §5's eleven steps in order. **Within one step, the first
offending byte in the document wins.** A step with no byte location (an aggregate limit) reports its
category in this list's order. Categories form a closed list:

| Step | Categories |
| --- | --- |
| 1 | `document_limit_exceeded` |
| 2 | `invalid_utf8`, `json_grammar`, `nesting_limit_exceeded`, `string_limit_exceeded`, `token_limit_exceeded`, `member_limit_exceeded`, `array_limit_exceeded`, `duplicate_key` |
| 3–4 | `unknown_field`, `missing_field`, `wrong_type` |
| 5 | `invalid_name`, `duplicate_function`, `unknown_type_tag`, `invalid_signature`, `unknown_op` |
| 6 | `nonintegral_number`, `number_out_of_range` |
| 7 | `invalid_entry` |
| 8 | `invalid_register`, `operand_type`, `invalid_target`, `unknown_callee`, `call_arity`, `call_type`, `return_type`, `invalid_destination`, `invalid_trap_reason` |
| 9 | `fall_through` |
| 10 | `aggregate_function_limit_exceeded`, `aggregate_name_limit_exceeded`, `aggregate_register_limit_exceeded`, `aggregate_argument_limit_exceeded`, `aggregate_instruction_limit_exceeded` |

Diagnostics never echo attacker-controlled bytes beyond the category, the offset, and at most 64
bytes of the offending token, escaped.

## 6. Security metadata

- All input is untrusted (#880 D3); `Accept` makes the program well-formed, not trusted.
- No host JSON library, floating point or locale is involved; names are compared as exact scalar
  sequences, and duplicate keys as decoded byte sequences.
- I02 admits no effects. Effects and authority belong to I05 and are absent from scalar v0.1.
- The trusted base is the compiler that builds the decoder, the byte and string primitives, the
  allocator and the proof kernel (`CCAM-JSON-DECODER.md` §8).

## 7. Vectors

These are the vectors I02 v0.1.0 requires. Each is tagged **existing** (with its path) or **missing**,
in which case it becomes a G2 task. None has been run against a decoder for this contract, because
the Capstan-native decoder does not exist yet; that decoder is G2's main deliverable for I02.

| Group | Vectors | Status |
| --- | --- | --- |
| Single-frame execution | 23 programs with expected profile and normative outcomes | existing: `verification/ccam_sf_vectors.json` (also generated into Lean, `verification/lean/CapstanVerification/SFVectors.lean`); run against the in-memory evaluator by `scripts/run-ccam-sf-vectors.py` (`tests/run.sh` line 630), not through a decoder |
| Numbers (accept) | `1.0`, `1e0`, `100e-2` → 1; `-0`, `-0.0`, `0e999999` → 0; `9223372036854775807.0` → MAX; `-9223372036854775808e0` → MIN | missing |
| Numbers (reject) | `9223372036854775808` (range); `1e-1` (nonintegral); `1e999999` (range); `1e-999999` (nonintegral); `true`, `null` (type); `01`, `+1`, `--1`, `1.`, `1e` (grammar); a 4,097-byte numeric token (limit) | missing |
| Indices | maximum index and one above; an index equal to the count | missing |
| Objects and strings | duplicate keys, literal and by equivalent escapes, at every depth; unknown, missing and wrongly typed fields; lone surrogates, overlong and truncated UTF-8; NUL in names; canonically equivalent but byte-distinct names stay distinct | missing |
| Ceilings | every row of §4 at the limit and one over; capacity-arithmetic overflow; maximum nesting without host-stack growth; malformed final byte of a maximum-size document | missing |
| Priority | documents with two faults in different steps, and two in the same step at different offsets; the reported category and offset must match §5 | missing |
| Isolation | every rejected document constructs no frame; whitespace and member reordering do not change `Accept(P)` | missing |

## 8. Proof relation

The HOL kernel in Capstan is the proof of record (RFC Amendment 2). The relation I02 must satisfy,
from `CCAM-JSON-DECODER.md` §8, is restated as statements over the decoder function `decode`:

1. **Numbers:** for a token `s` in the JSON number grammar, the exact value is `v` exactly when `s`
   denotes `v` mathematically, with `v` an integer in range (§3).
2. **Bounds:** the scanner's token spans, string arena and container stack stay within §4's ceilings at
   every step.
3. **Duplicates:** an object is rejected exactly when two of its decoded keys are equal byte sequences.
4. **Shape:** `decode b = Accept P` implies `P` conforms to the schema.
5. **Validity:** `decode b = Accept P` implies that `P` satisfies the premises of the multi-function
   machine model (the theorems of `docs/architecture/E2E-CALLS.md`).
6. **Isolation:** `decode b = Reject …` implies that no frame is constructed.
7. **Refinement:** the Capstan decoder refines the HOL definition of `decode`. A model of the parser
   alone does not prove the Capstan parser.

At G1 this relation is the specification. Proving it is G3.

## 9. Acknowledgements required to freeze

| Role | Who | Acknowledged |
| --- | --- | --- |
| Producer: CCAM | David, or an outside reviewer he engages (Q1) | pending |
| Consumer: Formal | David, or an outside reviewer he engages (Q1) | pending |
| Consumer: Native | David, or an outside reviewer he engages (Q1) | pending (the author's own "yes" of 6 December 2026 does not count under Q1; §10, finding 4) |
| Consumer: Frontend | David, or an outside reviewer he engages (Q1) | pending |
| Programme authority | David | decision D-G1-1 taken, 6 December 2026; freeze pending |

When every row is acknowledged, the freeze is recorded in `G1-DECISION-RECORD.md` §4 and in
`G1-DECISION-LEDGER.md` (X01 resolved by D-G1-1, and X02's ordering by §5) through the docs lane.
Until then I02 v0.1.0 is a freeze candidate. The coordination comments of 6 December 2026 that
called it frozen when #884 merged recorded approval to merge a candidate, not the
acknowledgements this section requires, and are superseded [G1-C1, David, 23 December 2026].

## 10. Re-grounding for the G1 close (23 December 2026)

Re-checked by Claude (review session, G1 close sub-agent) against `main` **66ea208b** and the
integration train 4 stack **1a4204ec**. Train 4 (static-pie musl, the ASLR and DEP start-up check)
touches no file this contract binds. The author of this re-grounding acknowledges nothing (Q1).

### 10.1 What was checked

The bound documents are unchanged since this contract was written, except the decoder amendment
it asked for: `CCAM.md` was last changed on 29 November 2026 (c61204c5) and
`ccam-v0.1.schema.json` before that; `CCAM-JSON-DECODER.md` last on 7 December 2026 (97c05b6a).
The sections cited exist as cited: CCAM.md §§2–3, 5–7 and 10; the decoder's §4 ceilings (lines
64–82; the table matches §4 above), its §5 eleven steps (lines 88–102) and its §8 obligations. The
single-frame slice limits (4,096 registers, 65,536 instructions) are in CCAM.md §6 (line 142).
`scripts/validate-ccam-sf-vectors.py` was run: 24 unique vectors (23 in profile and SF-X01 out of
profile) passed its strict checks. Nothing else was run.

### 10.2 Findings

1. **No decoder exists.** At 66ea208b there is still no CCAM JSON decoder in Capstan
   (`verification/ccam_core.cap` lines 377 and 1327 say so; `CCAM-JSON-DECODER.md` line 3, "not yet
   implemented"). Every decoder vector in §7 therefore stays missing, as §7 already said.
   *Disposition: deferral to G2, as planned; no contract change.*
2. **The decoder document was amended.** §3 asked the docs lane to amend
   `CCAM-JSON-DECODER.md` §3; it was done on 7 December 2026 (lines 3, 58–60, 66).
   *Disposition: corrected in the text (§3).* One residue: the decoder's §8 obligation 1 still
   says "the signed-64 integer-token grammar", which can be read as the superseded lexical rule;
   §8 item 1 above governs. *Disposition: docs-lane editorial correction.*
3. **Two records of the freeze disagree.** On 6 December 2026 the #25 coordination comments said
   that #884 was merged "with David's approval, ahead of the acknowledgements: I02 v0.1.0 is
   frozen", and `docs/STATUS.md` line 29 repeats that I01 and I02 were recorded as frozen. This
   contract (§9, and Q1 of 9 December) says it is frozen only when the acknowledgements are
   recorded, and none has been (none found on #25 or #1033). Approval to merge a candidate is not
   the acknowledgement §9 asks for. *Disposition: David to confirm which record stands; this file
   keeps "freeze candidate" until he does, and the docs lane should then correct `STATUS.md`.*
   **Disposed of by G1-C1** (David, 23 December 2026): it was a freeze candidate, and it freezes
   with the G1 decision record once acknowledged (Status, §9). The docs lane corrects
   `docs/STATUS.md` line 29 to match.
4. **The author's own acknowledgement.** §9 recorded "yes, 6 December 2026" for Native from the
   session that wrote the contract. David's decision Q1 (9 December) says the author and any agent
   it starts must not acknowledge, and that the rule applies to WP1's rows.
   *Disposition: corrected in the text (§9), following Q1.*
5. **CCAM v0.2-M step 1 landed** (#1095–#1098, #1103, #1105, #1131–#1139): a separate schema
   (`docs/architecture/ccam-v0.2-m.schema.json`) and validator (`verification/ccam_m.cap`), and a
   v0.1-to-v0.2-M conversion (`verification/ccam_m_v01.cap`, obligation M-SUB-01) that runs v0.1
   programs in both machines. None of it changes CCAM v0.1 or this contract. A v0.2-M document is
   not an I02 v0.1.0 input. *Disposition: none needed.*
6. **The proof relation and `cap_sem`.** The action plan (WP1) asked for the proof relation to
   `cap_sem`. That relation belongs to lowering, I01, not to decoding; it is now partly proved
   there (`lib/hol/ccam_lower.cap`, integer expressions, 9 December 2026; see I01 §10). The HOL
   model of the single-frame CCAM v0.1 fragment that §8 item 5 would target exists
   (`lib/hol/ccam.cap`). Nothing about `decode` is proved. *Disposition: no change; noted.*
7. **Other landed work** (the decision 8 launcher and path types #1117, CWE-681 #1134, CWE-252
   #1143, opaque enums #1116, generational GC #1075 and #1101, full-output snapshots #1199) touches
   no file this contract binds. *Disposition: none needed.*

### 10.3 Vectors

Existing: the single-frame execution corpus, `verification/ccam_sf_vectors.json` (23 vectors). It
tests the evaluator and the single-frame validator in memory, not decoding. Missing (G2): every
decoder group of §7 (numbers accept and reject, indices, objects and strings, ceilings, priority,
isolation).

### 10.4 Ledger items (`G1-DECISION-LEDGER.md`, not edited here)

| Item | What this contract does | Evidence today |
| --- | --- | --- |
| X01 | Resolves it by decision D-G1-1: the mathematical reading of JSON numbers for v0.1; a strict profile is a new version (§3) | David's decision of 6 December 2026, and the decoder document amended to match. No vector and no proof: the decoder does not exist |
| X02 | Fixes the rejection order (§5) and isolation (§2): malformed input is rejected before any frame exists | the CCAM-SF corpus: SF-012 (zero fuel traps before dispatch), SF-011 (uninitialised register), SF-015 to SF-019 (malformed programs rejected before execution; SF-019 an unreachable fall-through). No decoder-level ordering vector |
| X10 | Fixes the admission ceilings (§4), separate from fuel and depth | specification only; no ceiling vector. The implemented limits and their vectors are a G2 obligation that blocks the G2 gate [G1-C8, David, 23 December 2026] |

### 10.5 Ready to freeze?

Ready, once acknowledged. Finding 3 is settled by G1-C1. The contract matches the bound
documents at 66ea208b; the gaps (no decoder, no decoder vectors, no proof) are G2 and G3 work that
G1 does not require.

### 10.6 Decisions of 23 December 2026

David took decisions G1-C1 to G1-C11 as recommended (`G1-DECISION-RECORD.md` §§3–4). For this
contract:

| Decision | Findings disposed of | Where applied |
| --- | --- | --- |
| G1-C1 (I02 was a freeze candidate and freezes with the decision record) | finding 3 | Status; §9 |
| G1-C8 (open ledger parts are G2 obligations, each blocking the G2 gate) | the X10 row of §10.4 | §10.4 |

No other decision bears on I02. Findings 1, 2 and 4 to 7 keep the dispositions given above.
