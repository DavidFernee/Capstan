# G1 WP1: interface I02, the scalar CCAM program document, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, 6 December 2026, under the G1 action plan (#883). It becomes frozen
  when the acknowledgements in §9 are recorded. Until then nothing here is normative.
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
v0.1. A strict lexical profile is allowed only as a separately versioned profile. The docs lane is asked
on #25 to amend the decoder document to match.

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
| Single-frame execution | 23 programs with expected profile and normative outcomes | existing: `verification/ccam_sf_vectors.json` (also generated into Lean) |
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
| Producer: CCAM | the CCAM owner on #25 | pending |
| Consumer: Formal | the proofs lane | pending |
| Consumer: Native | native-path lead (this session) | yes, 6 December 2026 |
| Consumer: Frontend | the frontend owner on #25 | pending |
| Programme authority | David | decision D-G1-1 taken, 6 December 2026; freeze pending |

When every row is acknowledged, the freeze is recorded in `G1-DECISION-LEDGER.md` (X01 resolved by
D-G1-1, and X02's ordering by §5) through the docs lane.
