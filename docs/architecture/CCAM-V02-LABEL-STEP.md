# CCAM v0.2-M label step: design notes for R1, R2 and G2-15

**Status:** design notes, written on 14 December 2026 by the review session's CCAM sub-agent.
**Partly superseded (25 December 2026).** Scalar labels and the pc rule are implemented as the
source rule was built, not as sketched here: the labels are `tainted` and, for integers, `binary`; the
origin mark is derived by an analysis and is not written in a type; and the pc rule is the choice
analysis of `CCAM-V02-VALIDATOR.md` §3c. Of the intrinsics, those of section 3 but `taint` (which
the lowering writes as `bytes_concat`) are implemented (steps 2.10 and 2.11), without the `derived` mark. The declared decision of §5, a whole value compared with a literal in the
same block, gives a plain `bool` in the label checker (step 2.14); the choice analysis still judges what
a branch on it decides, as the source does.
It describes how CCAM will carry the approved answers R1, R2
and G2-15 of amendment 1 (`docs/proposals/CCAM-V02-M-AMENDMENT-1.md`, approved as decision 2 of
14 December), together with the integer labels and the pc rule they rest on (decisions 9–11 and
14–19 of 13 December). This is step 2.14 of `CCAM-V02-MIGRATION-PLAN.md`.

**When it lands.** I8 (decision 9) requires CCAM to mirror each source rule *in the same
release* as the source checker, so that the validator never refuses what the checker accepts
and never accepts what it refuses. Each part below is therefore implemented in the release
that lands its source rule in the implicit-flow stack (#1109, #1110, #1114, #1121, #1122,
#1124, #1128 and their successors), and **its exact form follows the source rule as merged**.
Where these notes and the merged source rule differ, the source rule wins and these notes are
corrected. The coordinator says when the work starts; it is not part of the group 2 stack.

## 1. What the label checker knows today

`verification/ccam_m_labels.cap` is one pass over the instructions. Labels are part of byte
string types (`bytes L`), types are exact, so moves, calls, fields, cells and optionals carry a
label unchanged, and only the instructions that make, read or sink a byte string need a rule
(`CCAM-V02-VALIDATOR.md` §3c). Integers and booleans carry nothing, and control flow is not
considered. Q-L6 and Q-L7 record that gap.

## 2. Types: labels and origin marks on scalars

- **Integer and boolean labels (I3, decision 19).** `int` and `bool` (and their optionals) gain
  an optional label: `int tainted`, `bool tainted` (a scalar drawn from input: the source's
  `Tainted int`/`Tainted bool`) and `int binary` (the source's `ByteInt`, G2-16). An unlabelled
  `int` is program-owned. As for byte strings, the label is part of the type, so registers,
  fields, cells, parameters and results carry it unchanged, and `move` between different labels
  is a type error.
- **Origin mark (decision 15, R1).** Every byte string and scalar type carries a mark, one of
  `none`, `marked` (came from input, possibly validated or escaped) or `derived` (computed from
  marked data by arithmetic, byte access or a digest, rather than by a validator or escaper).
  Written as a suffix (`bytes trusted marked`, `int derived`); absent means `none`. `tainted`
  implies at least `marked`.
- **Propagation.** An operation's result takes the strongest label and the strongest mark of its
  operands: `none < marked < derived` for the mark. Arithmetic, comparison, bit and wrapping
  operations (G2-1), `bytes_at`, `bytes_len`, `bytes_slice`, `bytes_concat` all propagate.
  `bytes_at`/`bytes_len` of marked bytes give a `derived` integer (byte access), and of
  `tainted` bytes a `tainted` integer; of `binary` bytes, an `int binary`.
- **Into text (decision 11).** `int_to_bytes` and `bytes_from_byte` of a labelled or marked
  integer give `tainted` text whose mark is the operand's; of an `int binary`, `log` and
  `tainted` respectively (SPEC's `ByteInt` rules). Only an unlabelled, unmarked integer gives
  `trusted` text. This reverses the vector that today asserts `int_to_bytes` of a tainted byte
  joins `html` as `trusted` (`verification/ccam_m_label_tests.cap`).
- **Sources.** Input effects (G2-2) give `tainted marked`. Literals are `none`.

## 3. R1: intrinsics keep the mark

The intrinsics of R1 compute their result and keep the operand's mark:

| Intrinsic | Operand | Result |
|---|---|---|
| `escape_html`, `escape_log`, `escape_csv` | `bytes L m`, L not `secret` | `bytes html/log/csv m` |
| `escape_json` | `bytes L m` | `bytes trusted m` |
| `validate_ident` | `bytes tainted m` | `bytes trusted? m` |
| `validate_path`, `validate_name` | `bytes tainted m` or `bytes trusted m` | `bytes trusted? m` |
| `validate_int`, `validate_range` | `bytes tainted m` | `int? marked` (origin-marked, not labelled) |
| `taint` | `bytes L m`, L not `secret` | `bytes tainted m`, bytes unchanged |

- **Every validator and escaper refuses a `derived` operand** (`label_derived`). So a digest, a
  checksum or text rebuilt from bytes cannot be made storable by validating or escaping it again.
- **No intrinsic lowers a mark.** `unmark` (decision 10) removes an integer's `tainted` label only
  under the exemption of §6, and leaves the value counted as `derived`, mirroring the source's
  transfer rule `derived(unmark(e)) = true` (#1110).
- Each intrinsic has a reference definition in Capstan, which the evaluator runs, and vectors.

## 4. R2: derived values are compare-only (decision 14b)

- A `derived` value may be: moved, passed, returned, stored in a register, field or cell of the
  same mark (types are exact), and **compared**: `bytes_eq` and `eq_i` with any operand,
  and the constant-time comparison Seachest exposes. The comparison's result is a `bool` that is
  a decision about input (§5).
- It may not: reach any sink or effect argument, join text (`bytes_concat` with a non-derived
  operand of a text label), become text (`int_to_bytes`, `bytes_from_byte`), be validated or
  escaped (§3), or be ordered (`lt_i`, `bytes_cmp`), since an ordering reveals more than equality.
- So an unkeyed digest of marked data, however computed (Seachest's digest or a hand-written
  hash), can only be compared. Storing or publishing one goes through 14c's AES-CMAC under an
  opaque deployment key: Seachest's result type for it is a record that G2-4 restricts to
  Seachest's module, and which is `none`-marked because the key is the deployment's.
- **Required negative vectors:** `hash(validate_ident(x))` written to a file; a hand-written hash
  over the bytes of validated input written out; a digest turned into hex and validated again; a
  digest's bytes ordered; and rebuilding input through `validate_ident(part) == "lt"` inside a
  loop over its parts (with §5's I5).

## 5. The pc rule: R4 and I5

The label checker becomes a flow analysis per function (still separate from the structural
validator and sharing nothing with the source checker, RFC §21.1 item 2).

- **Regions.** A `branch` on a `tainted`, `marked` or `derived` `bool`, a `branch_none` on a
  labelled or marked optional, and a `match_tag` on a group reference whose variant was chosen
  under labelled control (recorded per allocation site by the analysis; conservatively, any
  `match_tag` whose object was built under a labelled pc) open a region that ends at the branch's
  immediate post-dominator. Regions nest; the pc is the strongest label and mark of the open
  regions.
- **Declared decisions** do not raise the pc (I1–I9): a whole-value `bytes_eq` of a labelled
  value with a `bytes_lit` register defined in the same block; a `branch_none` on the result of
  a validator intrinsic; and the forms the source accepts for `parse_enum` and constant-pattern
  `match`, which these notes will state once the source rule for them merges. A comparison of
  marked or derived data is **not** a declared decision inside a loop whose trip count comes
  from input (I5): a loop whose exit branch is under a labelled pc.
- **R4 under a labelled pc** (numbers included, as recorded with decision 9):
  - no `bytes_lit` reaches an effect, joins a text label or is returned;
  - no write to a register that is live at the region's end (it would carry the choice out);
  - no `set_field`, `array_set` or `init_global` on an object not allocated inside the region;
  - building a variant (`new_record` of a member and `as_group`) whose reference outlives the
    region counts as a write;
  - a call is allowed only to a function whose summary shows none of these (summaries to a fixed
    point over the call graph, as the definite-assignment analysis of globals does).
  Each refusal is `label_implicit_flow` with the instruction's location.
- **Traps under a labelled pc** follow the source rule (whether an overflow or a failed check that
  input decides is accepted), so that CCAM and the checker agree.

## 6. G2-15: the pinned compiler's exemption

*Implemented on 26 December 2026* (migration plan, step 2.13), with two differences from the text below. The digest is of
the canonical fragments (`CCAM-V02-VALIDATOR.md` section 2b), not of JSON, and it is computed by the build
(`make ccam-compiler`). The audit counts `unmark` sites; the relaxed choices are not counted, since the whole
analysis of them is skipped for that program.

Decision 16 exempts the whole pinned compiler from §5's declassification limits, because the
compiler cannot compile itself under them. In CCAM the exemption is **keyed to the validator's own
pinned input**, and nothing in a document can ask for it.

- **The pin.** When the toolchain is built, the compiler's own lowered v0.2-M document is produced
  from its pinned sources (the same set decision 16 and #1114 use), canonicalised (the schema's
  closed form, keys in schema order, no insignificant whitespace), and its SHA-256 is computed
  with Seachest's small public SHA-256 function (decision 13). The digest is written into a
  generated file the production validator is built with, as `build/privileged_table.cap` is
  generated for the compiler.
- **The check.** `ccam_m_validate` canonicalises the document it is given and computes the same
  digest. If and only if it equals the pinned digest, the label checker runs with the exemption;
  otherwise the full rules apply. There is no flag, attribute, instruction, function name or
  module name that grants it, so a document containing exact copies of compiler functions, or a
  lowering bug that writes a flag, gets nothing.
- **What it relaxes:** only declassification: §5's region rules (R4, I5) and the use of
  `marked`/`derived` comparisons as decisions, and `unmark`. **What it keeps:** every sink rule,
  secret confinement, R2 (a derived value still never reaches a sink), construction and read
  restrictions (G2-4, G2-6), linearity (G2-14) and every structural rule. The compiler's output
  stays protected by the `CSource` sink type, as decision 16 says.
- **Audit.** The validator reports how many relaxed checks the exemption covered, beside the count
  of `unmark` sites; CI holds both under a ceiling that only a reviewed change may raise
  (decision 10's rule).
- **Test toolchain.** Repository tools and compiler mutants get the source exemption only from the
  test toolchain under an explicit option (#1085). Likewise, only a validator built for the test
  toolchain may hold further pinned digests, each named in its build, never the production
  validator.
- **Bootstrap.** The pin depends on the compiler's lowering of itself, so it is computed after the
  compiler is built and before the validator is; the validator is not part of the compiler's own
  lowered document. A change to any pinned compiler source changes the digest, and the build
  regenerates it; a stale pin fails closed (the compiler's document is then checked under the full
  rules and refused).

## 7. Order of implementation (in the label step)

1. Types and propagation (§2) with no new refusals except where the source already refuses
   (`int_to_bytes` and `bytes_from_byte` of labelled integers), landing with the source's
   labelled scalars and decision 11.
2. R1 intrinsics and the mark (§3), with the source's validators and escapers.
3. R2 compare-only (§4), with the source's 14b rule.
4. The pc rule (§5), with the source's R4/I5 rules; then G2-15 (§6), in the same release, since
   the compiler's own document needs it from that point.
