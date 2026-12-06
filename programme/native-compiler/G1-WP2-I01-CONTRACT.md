# G1 WP2: interface I01, the checked source program, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, 7 December 2026, under the G1 action plan (`G1-ACTION-PLAN.md`). It
  becomes frozen when the acknowledgements in §9 are recorded; until then nothing here is normative.
  It is stacked logically on WP1 (I02, #884): the scalar subset below lowers to I02 v0.1.0.
- **Author:** Claude (native-path lead session).
- **Interface:** I01, Capstan source bytes to the checked program that lowering consumes
  (`docs/architecture/LANGUAGE-CORE.md` §§2–8, `TYPED-IR.md` §§1–4 and 8–10, `docs/SPEC.md`). It
  replaces the candidate `G1-B01-SOURCE-CONTRACT.md`.
- **Producer:** Frontend (lexer, parser, checker). **Consumers:** CCAM (lowering), Formal, Native,
  Security.

## 1. Version and scope

I01 v0.1.0 covers the **scalar subset** that lowers to CCAM v0.1:

- `int` and `bool` locals, each with an initialiser;
- exact checked arithmetic and comparison; short-circuit `&&` and `||`;
- structured control flow (`if`, `while`, `for`, `break`, `continue`, `return`);
- direct calls between typed functions;
- an `int` or `void` entry; `bool` only as an internal return type.

Anything else (strings, aggregates, effects, policies, secrets) is **rejected before any artifact
is published** by the scalar profile, never silently lowered another way or sent to the C backend
(`G1-BUILD-READINESS.md` step 4). Later profiles (managed, effects) are later I01 versions.

## 2. Inputs and outputs

- **Input:** the source bytes of the entry file and every file it imports, untrusted, together
  with the profile name (`scalar-v0.1`) and the compiler's identity.
- **Output:** exactly one of:
  - `Accept(S)`: `S` is the **checked snapshot** (§3);
  - `Reject(diagnostics)`: at least one error, in the deterministic order of §5. No artifact, and no
    partial program, is published.

## 3. The checked boundary (X09)

The producer proposes, for acknowledgement, the **immutable checked snapshot** over revalidation:

- The checker's output is a closed, typed tree that later stages read and never change. It includes
  stable binding identifiers for every local, parameter and function, every signature, which
  declarations are initialised, and scope and control-flow facts.
- A node's optional, mutable type field is not authority. Lowering reads types from the snapshot
  only.
- No annotation in the source, and no field a later stage adds, can grant an effect or skip a check.
- The snapshot is bound to the source bytes, the import manifest, the profile and the checker
  identity, by digest (X12). Its source map (spans) is out of band, bounded, and never executable.

Revalidation (re-checking a mutable tree before lowering) was the alternative. The snapshot is
proposed because it makes "lowering saw exactly what the checker approved" a property of one data
structure rather than of two passes agreeing.

## 4. Semantics fixed at the boundary

- **Literals:** a decimal token is at most `2^63-1`; unary minus is a separate operator; `MIN` keeps
  its hexadecimal form. This lexical rule is distinct from I02's mathematical reading of JSON
  numbers (D-G1-1, X01): they are different grammars at different boundaries.
- **Arithmetic:** `MIN / -1` traps (overflow); `MIN % -1` is 0; no host overflow is ever observable.
- **Evaluation order:** left operand, then right; arguments left to right; a skipped short-circuit
  operand is not evaluated. Compound assignment (X05) reads its location and old value before the
  right-hand side, and checks the location again before the store.
- **Initialisation (X02):** a local is read only after definite assignment (a checker rule). The
  machine's dynamic check for uninitialised registers stays mandatory regardless.
- **Control flow:** `continue` in a `for` runs the step; `break` skips it. A `void` function falling
  off its end returns. A reachable fall-through in a non-`void` function is rejected. Unreachable code
  is still checked.
- **Cost:** fuel corresponds to the canonical CCAM lowering, not to source expressions. No
  optimisation is claimed to preserve fuel without a proof (I07).
- **Traps:** the source map keeps each trap's operation identity and location.

## 5. Admission and failure priority

Ceilings in force (decision D-G1-5: both layers keep their own, and the tighter applies):

| Resource | Maximum | Where |
| --- | ---: | --- |
| One source file | 16 MiB | `MAX_SOURCE_BYTES` |
| All sources in one compilation | 32 MiB | `MAX_TOTAL_SOURCE_BYTES` |
| Native loader's documented ceiling | 64 MiB | so 32 MiB is effective |
| Imported files | 256 | `MAX_IMPORT_FILES` |
| Tokens, all files | 500,000 | `MAX_TOTAL_TOKENS` |
| Syntax-tree nodes, all files | 150,000 | `MAX_TOTAL_AST_NODES` |
| Nesting depth | 1,000 | `MAX_NESTING` (CWE-674) |
| Syntax errors before stopping | 50 | `MAX_SYNTAX_ERRORS` (CWE-400) |

Each ceiling is checked before the storage it bounds is allocated. The parser's physical stack must
stay bounded within the nesting ceiling; the implementation is recursive today, so this is a G3
obligation to measure.

**Failure priority:** reading and size (per file, in load order), then lexing, then parsing, then
imports, then checking, then the scalar-profile admission check. Within a phase, diagnostics are
reported in file load order and then source position. A rejection's diagnostics are deterministic
for the same input.

## 6. Security metadata

- Source is untrusted (#880, D3). Import paths are relative, within the project, and cannot traverse
  out (CWE-22, already enforced).
- The checker's security rules (taint, CWE checks, R2 for public routes) are part of "checked". The
  scalar profile admits none of the constructs they govern, so for I01 v0.1.0 they reject rather than
  pass anything through.
- The trusted base is the compiler binary, its runtime, and the bytes of the files it read.

## 7. Vectors

| Group | Vectors | Status |
| --- | --- | --- |
| Evaluation order | operands, arguments, compound assignment | existing: `tests/accept/operand_evaluation_order.cap`, `order.cap`, `compound_assignment_order.cap` |
| Short circuit | the skipped division | existing: `tests/accept/short_circuit.cap` |
| MIN arithmetic | `MIN % -1`, `MIN / -1`, `-MIN` | existing: `tests/accept/remainder_min_minus_one.cap`, `tests/runtime/range_divide_minus_one.cap`, `range_negate_min.cap`, `integer_overflow.cap` |
| Initialisation and returns | uninitialised read; missing return | existing: `tests/reject/uninitialised_variable.cap`, `missing_return.cap` |
| Scope | shadowing | existing: `tests/reject/shadowing.cap` |
| Imports | absolute path, traversal, missing file | existing: `tests/reject/import_absolute.cap`, `import_traversal.cap`, `tests/diagnostics/missing_import.cap` |
| Recovery and bounds | end of file, a lead byte at the end, nesting, error count | existing: `tests/recovery/` |
| Admission ceilings | each row of §5 at the limit and one over | missing (partly covered by the compiler's own budget tests) |
| MIN literal forms | `9223372036854775808` rejected; the hexadecimal form accepted | missing |
| Profile rejection | each construct outside the scalar subset rejected with no artifact | missing |
| Snapshot integrity | a lowering stage that changes the snapshot, or reads a type outside it, fails | missing (needs the snapshot, a G2 deliverable) |
| Loops | nested `break`, `continue` with `for` steps | missing as a dedicated scalar vector |

## 8. Proof relation

With the HOL kernel as the proof of record:

1. **Typing:** an accepted snapshot is well typed, and lowering preserves types.
2. **Binding:** each source name resolves to one binding identifier, and lowering maps it to one
   register.
3. **Simulation:** the evaluation order and traps of §4 simulate the lowered CCAM program step by
   step (the end-to-end theorems already cover the expression and statement subset: theorems 4–6
   of `docs/architecture/E2E-SLICE.md`).
4. **Determinism:** lowering is a function of the snapshot alone.
5. **Bounded admission:** each §5 ceiling holds before allocation.
6. **Source map:** each trap's location in the map is the source operation that produced it.

At G1 this is the specification; proving it is G3.

## 9. Acknowledgements required to freeze

| Role | Who | Acknowledged |
| --- | --- | --- |
| Producer: Frontend | the frontend owner on #25 | pending (the snapshot decision, §3) |
| Consumer: CCAM | the CCAM owner | pending |
| Consumer: Formal | the proofs lane | pending |
| Consumer: Native | native-path lead (this session) | yes, 7 December 2026 |
| Consumer: Security | the security owner | pending |
| Programme authority | David | D-G1-5 taken, 6 December 2026; freeze pending |
