# G1 WP2: interface I01, the checked source program, v0.1.0 (freeze candidate)

- **Status:** freeze candidate, re-grounded for the G1 close on 23 December 2026, awaiting
  acknowledgement by David or an outside reviewer he engages. Prepared 7 December 2026 under the
  G1 action plan (`G1-ACTION-PLAN.md`). It becomes frozen when the acknowledgements in §9 are
  recorded (decision Q1 of 9 December 2026, `G1-OPEN-DECISIONS-PROPOSED.md`); until then nothing
  here is normative. Still unmet: the acknowledgements, and the conditions of
  `G1-DECISION-RECORD.md` §6. No code fix is among them: the exit-status fix that an earlier text
  of this contract required came from reading (i) of G1-C3, which reading (ii) replaced on 23
  December 2026 (§4; §10.7). David's decisions of 23 December 2026 settle §10's findings 3, 6 and
  9 (§10.6). I01 v0.1.0 was a freeze candidate
  when #886 merged, not frozen, and it freezes with the G1 decision record once acknowledged
  [G1-C1, David, 23 December 2026]. It is stacked logically on WP1 (I02, #884): the scalar subset
  below lowers to I02 v0.1.0.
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
  with the profile name (`scalar-v0.1`) and the compiler's identity. The route (production
  native, C, CCAM, or the test toolchain's direct ELF) changes one thing only, the exit-status
  rule of §4: the rule binds every route that turns `main`'s value into a process status, and the
  direct CCAM route makes none. So a `main` that returns a literal outside 0..255 is refused on
  every process-status route and accepted on the direct route, which reports the whole 64-bit
  value. In every other respect the route is not an input: no route admits a program that another
  route refuses [G1-C3 reading (ii); reconciled 27 December 2026].
- **Output:** exactly one of:
  - `Accept(S)`: `S` is the **checked snapshot** (§3);
  - `Reject(diagnostics)`: at least one error, in the deterministic order of §5. No artifact, and no
    partial program, is published.

## 3. The checked boundary (X09)

The boundary is the **immutable checked snapshot** [G1-C2, David, 23 December 2026]:

- The snapshot is a type that only the checker can construct. No other module can build a value
  of it, add to it, or change one, and lowering accepts no other input type. So a lowering cannot
  be handed an unchecked or altered tree at all: the property does not depend on lowering noticing
  and refusing one.
- The checker's output is a closed, typed tree that later stages read and never change. It includes
  stable binding identifiers for every local, parameter and function, every signature, which
  declarations are initialised, and scope and control-flow facts.
- A node's optional, mutable type field is not authority. Lowering reads types from the snapshot
  only.
- No annotation in the source, and no field a later stage adds, can grant an effect or skip a check.
- The snapshot is bound to the source bytes, the import manifest, the profile and the checker
  identity, by digest (X12). Its source map (spans) is out of band, bounded, and never executable.

Revalidation (re-checking a mutable tree before lowering) was the alternative, and is not
conforming: it makes "lowering saw exactly what the checker approved" depend on two passes
agreeing, where the snapshot makes it a property of one type.

The code does not yet have the snapshot: lowering reads the checker's mutable tree and
revalidates part of it (§10, finding 3). Building the snapshot, and making lowering take it as
its only input, is a **G2 obligation that blocks the G2 gate** (X09) [G1-C2, G1-C8, David, 23
December 2026].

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
- **Exit status (CWE-681):** no route narrows `main`'s value to a process status without the check
  [G1-C3 reading (ii), by the design principle at David's direction, 23 December 2026]. Every route
  that turns `main`'s `int` result into a process status (`capstan build`, `capstan run`,
  `capstan native` on the assembler path, and every release route) applies the rule: a `main` that
  returns a literal outside 0..255 is rejected (`tests/reject/main_status_literal_300.cap`,
  `main_status_literal_negative.cap`, `main_status_literal_large.cap`), and a value outside the
  range computed at run time stops the program with status 101 and CWE-681
  (`tests/runtime/main_status_256.cap`; decision 20 of 15 December 2026). The direct CCAM route
  (`capstan-test native --direct`, test toolchain only, G1-C5) makes no process status from `main`:
  it reports CCAM's whole signed 64-bit `Halt(int)` value in the result record (I03) and exits 0,
  so nothing is narrowed and the rule's subject does not arise; the checker's `main_status` flag
  (`compiler/checker.cap` line 32, applied at line 6467) is accordingly off there
  (`tools/native_driver.cap` lines 236–241). Silent narrowing is thus inexpressible on every route.
  A new route that makes a process status from `main` must apply the rule.

## 5. Admission and failure priority

Ceilings in force (decision D-G1-5: both layers keep their own, and the tighter applies):

| Resource | Maximum | Where |
| --- | ---: | --- |
| One source file | 16 MiB | `MAX_SOURCE_BYTES` (`compiler/ast.cap` line 11) |
| All sources in one compilation | 32 MiB | `MAX_TOTAL_SOURCE_BYTES` (`compiler/ast.cap` line 13) |
| Native loader's documented ceiling | 64 MiB | so 32 MiB is effective. No 64 MiB source ceiling is found at 66ea208b: the native driver applies the two rows above (`tools/native_driver.cap` lines 170–171; `CCAM-NATIVE-BACKEND.md` line 9) (§10, finding 2) |
| Imported files | 256 | `MAX_IMPORT_FILES` (`compiler/ast.cap` line 12) |
| Tokens, all files | 500,000 | `MAX_TOTAL_TOKENS` (`compiler/ast.cap` line 14) |
| Syntax-tree nodes, all files | 250,000 | `MAX_TOTAL_AST_NODES` (`compiler/ast.cap` line 15) |
| Nesting depth | 1,000 | `MAX_NESTING` (CWE-674; `compiler/parser.cap` line 3) |
| Syntax errors before stopping | 50 | `MAX_SYNTAX_ERRORS` (CWE-400; `compiler/parser.cap` line 17) |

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
- The trusted base is the compiler binary, its runtime (on Linux, musl's static C library and the
  ASLR and DEP start-up check linked into the compiler since train 4 merged; §10.2 finding 7), and
  the bytes of the files it read.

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
| Admission ceilings | each row of §5 at the limit and one over | partly existing: files, per-file bytes, total bytes, tokens and nodes at the limit and one over in `tests/unit/import_graph_budget.py` (`tests/run.sh` line 2378), the stage-0 and native-driver versions (lines 2379 and 1291); nesting and error count over the limit only (`tests/run.sh` lines 1689–1698 and 2533–2541). Missing: nesting at exactly 1,000 and 1,001; errors at exactly 50 and 51; all of them through the scalar profile |
| MIN literal forms | `9223372036854775808` rejected; the hexadecimal form accepted | existing for the full language: `tests/diagnostics/integer_literal_too_large.cap`; `tests/accept/const_negated_literals.cap` line 6 and `tests/runtime/const_negated_min.cap`. Missing through the scalar profile |
| Profile rejection | each construct outside the scalar subset rejected with no artifact | partly existing: a `string` local is refused by lowering with no functions (`verification/ccam_lowering.cap` lines 1267–1288). Missing for the rest, and the lowering admits literal byte output (§10, finding 5) |
| Snapshot integrity | a lowering stage that changes the snapshot, or reads a type outside it, fails to compile; no module but the checker can construct a snapshot | missing (needs the snapshot, a G2 obligation that blocks the G2 gate) [G1-C2, David, 23 December 2026] |
| Exit status (CWE-681) | On every process-status route, `main` returning a literal outside 0..255 is rejected and a computed value outside it stops with status 101; the direct CCAM route reports the whole signed 64-bit Halt value and makes no process status | existing: `tests/reject/main_status_literal_300.cap`, `main_status_literal_negative.cap`, `main_status_literal_large.cap`; `tests/runtime/main_status_256.cap`; the direct route's 64-bit Halt values in the I02/I03 vectors (MIN, MAX) [G1-C3 reading (ii), 23 December 2026] |
| Loops | nested `break`, `continue` with `for` steps | missing as a dedicated scalar vector (`break` and `continue` in one `while`: `verification/ccam_lowering.cap` lines 1342–1373) |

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
| Producer: Frontend | David, or an outside reviewer he engages (Q1) | pending (the snapshot is decided, §3, G1-C2) |
| Consumer: CCAM | David, or an outside reviewer he engages (Q1) | pending |
| Consumer: Formal | David, or an outside reviewer he engages (Q1) | pending |
| Consumer: Native | David, or an outside reviewer he engages (Q1) | pending (the author's own "yes" of 7 December 2026 does not count under Q1; §10, finding 8) |
| Consumer: Security | David, or an outside reviewer he engages (Q1) | pending |
| Programme authority | David | D-G1-5 taken, 6 December 2026; G1-C1, G1-C2, G1-C3 and G1-C8 taken, 23 December 2026; freeze pending |

## 10. Re-grounding for the G1 close (23 December 2026)

Re-checked by Claude (review session, G1 close sub-agent) against `main` **66ea208b** and the
integration train 4 stack **1a4204ec**. The author of this re-grounding acknowledges nothing (Q1).
Nothing was run for this section; it rests on reading the code and the tests named.

### 10.1 What was checked

The ceilings of §5 are the constants named, with the values stated (`compiler/ast.cap` lines
11–15; `compiler/parser.cap` lines 3 and 17), and the compiler, the native driver and the LSP all
apply the source budget (`compiler/main.cap` lines 533–534; `tools/native_driver.cap` lines
170–171; `tools/lsp.cap` line 1031). The §4 semantics match `LANGUAGE-CORE.md` §4 (lines 151–152,
`MIN / -1` and `MIN % -1`) and §5 (line 171, `for`, `continue` and `break`). Every vector file §7
lists as existing is present.

### 10.2 Findings

1. **Where the ceilings live.** The contract named the constants without their files.
   *Disposition: corrected in the text (§5).*
2. **The 64 MiB native-loader ceiling cannot be found.** No 64 MiB source ceiling exists in the
   code or the current documents at 66ea208b. The native driver applies the same 16 MiB and 32 MiB
   ceilings as the compiler (`tools/native_driver.cap` lines 170–171), and
   `CCAM-NATIVE-BACKEND.md` line 9 documents those. The effective ceiling, 32 MiB, is unchanged, so
   D-G1-5's "tighter applies" still gives the same answer. *Disposition: corrected in the text (the
   row is annotated, not removed); no contract change. David may wish to note that the two layers
   now share one value.*
3. **X09: the code is not a snapshot.** §3 proposes an immutable checked snapshot. The code has
   stable binding identifiers (`compiler/checker.cap` lines 30 and 352–357) that lowering uses
   (`verification/ccam_lowering.cap` lines 491–508), but lowering reads the checker's mutable tree,
   including each node's type field (`ccam_lower_checked_program(List<Node>)`, line 864; types at
   lines 176–184), and re-checks some of it: a test changes a node's type after checking and
   lowering refuses it (`verification/ccam_lowering.cap` lines 1757–1799). That is partial
   revalidation, the alternative §3 did not choose. No digest binds anything (X12).
   *Disposition: code gap for G2, which builds the snapshot. The choice itself is still awaiting
   the producer's acknowledgement (§9); David should confirm it, since the code today has gone the
   other way.* **Disposed of by G1-C2 and G1-C8** (David, 23 December 2026): the snapshot is
   confirmed, as a type only the checker can construct (§3); partial revalidation is not
   conforming; building it is a G2 obligation that blocks the G2 gate.
4. **The `cap_sem` simulation is partly proved.** §8 item 3 cited the end-to-end theorems for the
   native side. The source-to-CCAM side now has a proof for integer expressions (`+`, `-`, `*`,
   literals and variables): theorem `sim` of `lib/hol/ccam_lower.cap`, replayed in the kernel by
   `tests/run.sh` (library `ccam_lower`, lines 118 and 122); `CCAM-CORRESPONDENCE.md` line 3
   ("first part proved, 9 December 2026"). It is about a model of the lowering: nothing yet ties
   it to the output of `verification/ccam_lowering.cap` (`CCAM-CORRESPONDENCE.md` line 96).
   Comparisons, division, statements and calls are not proved. *Disposition: noted; §8 is the
   specification and is unchanged.*
5. **The lowering admits literal byte output.** §1 says strings are rejected before any artifact
   is published. `ccam_lower_checked_program` lowers `print` of a literal string to CCAM's
   `emit_bytes` extension (test at `verification/ccam_lowering.cap` lines 1573–1620), which is
   outside CCAM v0.1 proper (`verification/ccam_m_v01.cap` line 6). The direct backend refuses it
   (`unsupported_direct_instruction`, `verification/ccam_direct_elf.cap` line 263), but the
   assembler-backed backend accepts it and bounds it with its output-limit trap
   (`verification/ccam_native_x64.cap` lines 82–93 and 496–497). So on that route the subset
   admitted is wider than I01 v0.1.0. *Disposition: code gap; a scalar-v0.1 admission check that
   refuses `emit_bytes` before publication is a G2 task. No contract change proposed, unless David
   would rather admit literal byte output in a later I01 version.*
6. **Acceptance now depends on the route (CWE-681, #1134).** The checker's `main_status` flag
   (`compiler/checker.cap` line 32) makes `main`'s `int` result a process status in 0..255 on the
   production routes: a literal outside that range is rejected (line 6467), and other values are
   checked at run time (status 101). The CCAM route turns the flag off, because its `Halt` carries
   all 64 bits (`tools/native_driver.cap` lines 236–241). So `int main() { return 256; }` is
   accepted on one route and rejected on the other, but the route is not among I01's inputs (§2).
   *Disposition: contract change for David to accept: either add the route to I01's inputs, or
   state that the scalar-v0.1 profile is checked with the flag off (CCAM's `Halt(int)` is 64-bit)
   and that the 0..255 rule belongs to the process boundary (I03, I06).* **Disposed of by G1-C3**
   (David, 23 December 2026), in its revised reading (ii) (`G1-DECISION-RECORD.md` §4): the rule
   binds every route that turns `main`'s value into a process status, with the run-time check
   (status 101) kept at the process boundary; the direct CCAM route makes no process status and
   keeps the whole signed 64-bit `Halt` value (§2, §4). There is no code gap, and no code fix is a
   condition of the freeze. (This disposition first recorded reading (i), which reading (ii)
   replaced the same day; corrected 27 December 2026, §10.7.)
7. **Other landed work.** Ignored results as an error (CWE-252, #1143) apply to results of enum
   type, and opaque enums (#1116) are enum types; the scalar subset has neither. Path types (#1117)
   changed how the driver opens the workspace, not the import rule of §6, which still refuses
   absolute and traversing paths. Generational GC, CCAM v0.2-M and full-output snapshots touch
   nothing here. Train 4 links the compiler binaries static-pie against musl and adds a start-up
   check, which enlarges the trusted base of §6 ("the compiler binary, its runtime") by musl's
   static C library and that check. *Disposition: none, except that §6's trusted base should name
   musl once train 4 merges (corrected in the text then).*
8. **The author's own acknowledgement.** §9 recorded "yes, 7 December 2026" for Native from the
   session that wrote the contract. Q1 (9 December) says the author must not acknowledge, and
   applies to WP2's rows. *Disposition: corrected in the text (§9), following Q1.*
9. **Two records of the freeze disagree.** On 6 December 2026 the #25 coordination comments said
   that #886 was merged with David's approval and "I01 v0.1.0 is frozen"; `docs/STATUS.md` line 29
   says the same. This contract says it is frozen only once acknowledged, and none has been.
   *Disposition: David to confirm which record stands, as for I02 (I02 §10, finding 3).*
   **Disposed of by G1-C1** (David, 23 December 2026): I01 v0.1.0 was a freeze candidate, and it
   freezes with the G1 decision record once acknowledged (Status). The docs lane corrects
   `docs/STATUS.md` line 29 to match.

### 10.3 Vectors

Existing: evaluation order, short circuit, MIN arithmetic, initialisation and returns, scope,
imports, and recovery and bounds, at the paths in §7; admission ceilings for five of the eight
rows; MIN literal forms through the full compiler; profile rejection for a `string` local.
Missing (G2): ceilings at the exact limit for nesting and error count; every vector run through the
scalar profile; profile rejection for the other constructs, including literal byte output
(finding 5); snapshot integrity; nested loops with `for` steps.

### 10.4 Ledger items (`G1-DECISION-LEDGER.md`, not edited here)

| Item | What this contract does | Evidence today |
| --- | --- | --- |
| X09 | Fixes the immutable checked snapshot, a type only the checker can construct (§3) [G1-C2, David, 23 December 2026] | design only. The code does partial revalidation (finding 3); a mutated-type test exists (`verification/ccam_lowering.cap` lines 1757–1799), and stale bindings are refused (`invalid_local_binding`, line 496). Building the snapshot is a G2 obligation that blocks the G2 gate [G1-C2, G1-C8] |
| X01 | Keeps the source lexical rule distinct from I02's JSON numbers (§4) | `tests/diagnostics/integer_literal_too_large.cap`; `tests/accept/const_negated_literals.cap` |
| X02 | Definite assignment in the checker, with CCAM's dynamic check kept (§4) | `tests/reject/uninitialised_variable.cap`; CCAM-SF vector SF-011 |
| X05 | Source sequencing of compound assignment (§4); the managed-mode part belongs to I04 | `tests/accept/compound_assignment_order.cap`; the lowering snapshots the old value before the right-hand side (`verification/ccam_lowering.cap` line 734) |
| X10 | The source-admission budget, separate from fuel and wall time (§5) | the import-graph budget tests (§7). The missing ceiling vectors (nesting and error count at the exact limit, all through the scalar profile) are part of the G2 obligation on X10, which blocks the G2 gate [G1-C8, David, 23 December 2026] |
| X12 | States the digest binding of source, imports, profile and checker (§3) | design only; nothing is bound by digest today. The binding is a G2 obligation that blocks the G2 gate [G1-C8, David, 23 December 2026] |

### 10.5 Ready to freeze?

Ready with conditions. The facts are corrected, and David's decisions of 23 December 2026 settle
findings 3, 6 and 9 (§10.6). The gaps found (no snapshot, no profile admission check, missing
vectors) are G2 work; the snapshot is a G2 obligation that blocks the G2 gate (G1-C2, G1-C8).
Before I01 v0.1.0 can be acknowledged as frozen, the common conditions of `G1-DECISION-RECORD.md`
§6 must hold, I02 must be frozen with it or before it, and the §9 rows must be acknowledged by
David or an outside reviewer he engages. No exit-status fix is owed (§4; G1-C3 reading (ii)).

### 10.6 Decisions of 23 December 2026

David took decisions G1-C1 to G1-C11 as recommended (`G1-DECISION-RECORD.md` §§3–4). For this
contract:

| Decision | Findings disposed of | Where applied |
| --- | --- | --- |
| G1-C1 (I01 was a freeze candidate and freezes with the decision record) | finding 9 | Status |
| G1-C2 (the immutable checked snapshot, a type only the checker can construct; a G2 obligation that blocks the G2 gate) | finding 3 | §3; §7 (snapshot integrity); §9; §10.4 (X09) |
| G1-C3, reading (ii) (the exit-status rule on every route that makes a process status; the direct CCAM route makes none and keeps the 64-bit `Halt` value) | finding 6 | §2; §4; §7 (exit status) |
| G1-C8 (open ledger parts are G2 obligations, each blocking the G2 gate) | the X09, X10 and X12 rows of §10.4 | §3; §10.4 |

Findings 1, 2, 4, 5, 7 and 8 keep the dispositions given above. Finding 5 (literal byte output
admitted by the assembler-backed route) is a code gap for G2 that no decision of 23 December
changed: under §1 the scalar profile still refuses it before publication.

### 10.7 Reconciliation of 27 December 2026

Proposed by Claude (G1/G2 readiness session) after GPT's second readiness review
(`G1-DECISION-RECORD.md` §5a). It takes no decision and acknowledges nothing.

- **G1-C3.** §4 and §7 already carried reading (ii); the Status, §2, §10.2 (finding 6), §10.5 and
  §10.6 still carried reading (i), which would have refused `int main() { return 256; }` on the
  direct route and required a code fix. They now agree with §4. No rule of §4 changes, and the
  code did not change.
- **Trusted base.** Finding 7 deferred naming musl to the merge of train 4, which merged on 25
  December 2026 (UTC); §6 names it now.
- **Citations** were re-checked against `main` `8625c498` (`G1-POST-MERGE-CITATIONS.md`). The
  ceilings of §5 have the same values there.
- **Not changed, for David to know before signing:** a proposal to raise two §5 ceilings after
  the concurrency change lands (tokens to 1,000,000 and syntax nodes to 500,000) has not been
  decided. If I01 is frozen first, that change is a new I01 version.
