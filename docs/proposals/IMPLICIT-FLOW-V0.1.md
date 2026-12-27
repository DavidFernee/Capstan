# Implicit flow v0.1: text that input chooses is input

**Status:** accepted by David, 13 December 2026 (12:43): option D, with decisions I1 to I9 as
recommended except I7 (a cap on decision-table size), which is not adopted for now. Recorded as
decision 9 in `docs/architecture/DECISIONS-2026-12-13.md` (#1094). The rules of section 6 are
normative from that date, as amended and as built (the two sections before section 7); section 8 is the order of work, on `lane/language/implicit-flow-*`.
Written against `main` at `f7aa1473` on branch `lane/language/implicit-flow-design`. Coordination issue:
[#1033](https://github.com/DavidFernee/Capstan/issues/1033).
**Direction it answers:** David, 13 December 2026, on the implicit flow that decision S6 accepts:
"I'm not happy that can be done. Can we close it another way?" Governing rule: "Our design
principle must always be to make vulnerabilities inexpressible."
**Author:** Claude (review session, language-design sub-agent).
**Related:** [SINK-TYPES-V0.1.md](SINK-TYPES-V0.1.md) §6 limit 5 and decision S6; CCAM question
Q-L7 (`docs/architecture/CCAM-V02-VALIDATOR.md` on `lane/ccam/v02m-implicit-flow`, #1105) and
Q-L6 (integer labels); input labels D1 in [docs/SPEC.md](../SPEC.md).

## 1. The problem

This program compiles on `main`, with `capstanc check --release`, and prints `<`:

```java
if (let line = read_line(1024)) {
    if (line.at(0) == 60) { println("<"); }
}
```

No value flows from `line` to the output. The program *chose* a trusted literal because of a byte
of input. Repeated for every byte value and every position, a program rebuilds attacker-chosen
output out of literals the programmer wrote, and every literal is trusted at its sink:

| Sink | What a literal gets that computed text does not |
|---|---|
| `print`, `println` | literal parts are written as they stand; computed parts pass through `escape_log()` (S1). A loop that prints `""` (a line break) or a literal containing a control byte when it sees one in the input forges log lines (CWE-117) |
| `stdout_write`, `write_file`, `dir_write` | data channels that take any trusted `string`, *computed or not*; text rebuilt this way is trusted and is written unencoded. So S6's premise ("no sink accepts a computed `string`") does not hold for these three today, and rebuilt text reaches them as raw bytes, not "only as data" for another program to parse safely (see below) |
| `LogText`, `CsvText`, and the planned `CSource`, `JsonText`, `Arg` | these join only with themselves and with literals, so a literal chosen by input is joined as markup |
| `Html` | already resists: every `Html` value must be complete markup, so `h = h + "<"` is refused (CWE-79). Input can choose only among complete fragments |

The repository already contains the attack as an *accepted* test:
`tests/accept/provenance_binding_identity.cap` does `int item = input.at(0); if (item == 0) {
println("input"); }`. And the compiler does it legitimately all the time: the lexer selects
operator text from a literal table by comparing source bytes (`lex_op`, `compiler/lexer.cap`), the
diagnostic renderer re-encodes the source excerpt byte by byte into `LogText` (`compiler/ast.cap`,
the `ch == 92` branch), and the code generator writes C chosen by node kinds that came from those
bytes.

S6 (9 December) accepted this on the ground that "text rebuilt in this way reaches a sink only as
data". That holds for text rebuilt *into a `string`* that is later *printed* (it is computed, so
`println` encodes it), but not in two cases: literals written to a sink, or joined into a text
type, under a branch on input; and a rebuilt `string` handed to `stdout_write`, `write_file` or
`dir_write`, which take any trusted `string` and write it as given. The second case needs no
literal at the sink at all: `if (b == 60) { s = s + "<"; }` in a loop, then
`stdout_write(out, s)`, writes the attacker's bytes to a stream another program reads. Under the
rules of section 6 the store into `s` is refused (R4: literal text stored outside a labelled
region), which closes both cases with one rule; S2 (typed file contents) closes `write_file` and
`dir_write` again independently once it lands. The CCAM review found the same pattern one level down (`bytes_at` → `eq_i` → `branch` →
`bytes_lit "<"` → output, Q-L7) and correctly declined a CCAM-only rule, because it would refuse
programs the language accepts, the compiler first among them. So the rule belongs in the source
language, and CCAM mirrors it.

## 2. What the language does today

**Labels.** `Tainted` is a type; every input source returns it (SPEC, built-in functions). Scalars
have no label: `t.at(i)` is a plain `int`, `t.len()` a plain `int`, a comparison a plain `bool`.

**Data flow, not control flow.** `check_laundering` (`compiler/checker.cap`, "laundering analysis")
marks integers read with `.at()` from `Tainted` as *derived*, follows them through arithmetic,
locals, fields, collections, returns and integer parameters, and refuses two sinks: `char_str()`
of a derived integer, and trusted text *selected* by one (an index, a slice bound, a map key). Its
own header says: "Not tracked: information carried only by control flow." S0 deletes this
analysis once the sink types land (#991 showed it cannot be both sound and usable).

**D1 does count implicit flows, for one property.** The input-label analysis for public routes
(SPEC, "Input labels (D1, CWE-862)") is whole-program and alias-aware, and "a branch on labelled
data labels what it encloses, and the whole function if the branch can leave early; a function
called under such a branch labels its heap writes". It runs only for programs with a public type or
route, and it protects confidentiality across requests (L1, L2), not sinks. It shows that a pc label
is implementable in this checker, and it is the code a full option A would extend.

**Operations that decompose `Tainted` into scalars** (all on `main`):

| Operation | Result today | Carries the input's bits? |
|---|---|---|
| `t.at(i)` | `int`, unlabelled (laundering analysis marks it derived) | yes, a whole byte |
| `t.len()` | `int`, unlabelled (marked derived) | yes, the length |
| `t.slice(a, b)` | `Tainted` | stays labelled, but a one-byte slice compared with a literal is a byte decision |
| `t == "lit"`, `t != "lit"` | `bool`, unlabelled | one bit per comparison |
| `validate_int(t)`, `validate_range(t, lo, hi)` | `int?`, unlabelled | the whole value; `n == 60` then decides a byte |
| `validate_ident(t)`, `validate_path(t)` | `string?` | the whole text, as a constructor's output (S0) |
| `regex_match` / `regex_search` | `RegexMatch`: `matched()` bool, `start(k)`/`end(k)` int, `group(k)` `Tainted?` | positions and one bit; captures stay labelled |
| `text_find`, `text_count`, `text_split` (`lib/std/text.cap`) | `int`, `int`, `List<Tainted>?` | positions and counts; the parts stay labelled, the list length does not |
| `char_str(c)` | `string` | refused for a derived `c` by the laundering analysis |
| `taint_char(c)` | `Tainted` | labelled |
| `int_to_str(n)`, `$"{n}"` | `string`, fixed text for `println` (S1) | digits only; the laundering analysis marks it derived |
| list length of `List<Tainted>`, loop trip counts | `int`, unlabelled | the count |

There is no iteration construct over the bytes of a `Tainted`; byte loops are `for (i < t.len())`
with `t.at(i)`.

## 3. What can be closed, and what cannot

Any rule that lets input *decide* anything that is visible in output admits some rebuilding: a
program that prints `"yes"` or `"no"` for a well-formedness check has let input choose a literal.
And a compiler is, by definition, a program whose trusted output is chosen by its input at the
resolution of its tokens. So "input never selects a literal" would forbid every program that reacts
to input. The line that can be drawn, and that this proposal draws, is between two quantities:

- **Unbounded rebuilding.** A loop over the input (its bytes, its parts, its length) chooses a
  literal at each step, so the attacker controls output of any length, symbol by symbol. This is
  the attack, and the proposal makes it inexpressible outside a fixed, audited set of decoder
  modules.
- **Choice bounded by program text.** Outside such a loop, input can choose only at the decisions
  the source spells out, among the literals the source spells out: one choice per executed
  decision point, with no repetition controlled by input. To reproduce *m* attacker symbols from
  an alphabet of *k*, the source must contain *m* decision points over *k* literals. This cannot be
  closed without forbidding programs that react to input; it is not a laundering channel, because
  the whole output language is written in the program.

Repetition alone (printing the same literal block *n* times, for an input-controlled *n*) is a third,
harmless quantity: the output lies in L\* for a fixed L chosen by the programmer, and text types
whose literals are closed under concatenation (as `Html`'s complete-markup rule makes them) are
safe under it.

Timing and termination are excluded throughout, as in S6: whether and when the program stops can
truncate fixed output at an input-chosen point, which yields only prefixes of programmer text.

## 4. Options

Each option is described with: what it closes; what it rejects; how the compiler and the standard
library change; the CCAM mirror; the cost. "Variants" are: **V1** character by character
(`at` → compare → literal); **V2** integer codes (`validate_int` → `n == 60` → literal); **V3**
length (`len` or a list length → loop or compare → literal); **V4** loops that count up to a value
and then branch on the counter; **V5** branch tables (a 256-way `if` or `match` over a byte or an
enum); **V6** helper functions (the literal is written inside a callee called under the branch);
**V7** early exit (`if (b == 60) { return; }` followed by output).

### Option A: full information-flow control

A program-counter integrity label. Every `if`, `while`, `for`, `match`, `&&`, `||` and `?:` whose
condition depends on labelled data labels the region it controls, and the rest of the function or
loop when the region can leave early. Every write in a labelled region labels its target; calls in
a labelled region label the callee's writes; a sink write in a labelled region is refused unless
the condition passed through an explicit declassification point. This is Denning's model with a
checked declassifier, and what D1 already does for public routes.

- **Closes:** V1 to V7, and every rebuilding into a `string` as well (even text that a sink would
  encode). Sound up to the declassifiers, timing and termination.
- **Rejects:** without declassifiers, every program whose output depends on input in any way: every
  diagnostic of the compiler (400 `error_at`/`warn_at`/`report` calls in `compiler/checker.cap`,
  all under branches on nodes that descend from source bytes), every one of the 152 `emit` sites in
  `compiler/codegen.cap` and `compiler/native.cap`, every "invalid input" message. With
  declassifiers, it rejects whatever does not declassify, and the declassifiers are free to be
  written anywhere, so the residual is wherever a programmer puts one.
- **Compiler and library:** every decision the front end makes (token kind, keyword, operator,
  node kind) must be declassified, in the lexer and in the parser, and the checker's labels must
  flow through the whole tree; the analysis has to be whole-program and alias-aware (the D1
  machinery, run on every program rather than only on those with public routes).
- **CCAM:** a pc label on every `branch`, labels on every heap cell, and a `declassify` instruction;
  the validator re-checks it (it is the D1 label checker extended to control).
- **Cost:** the highest. It reintroduces a whole-program data-flow analysis, which is exactly what
  S0 removed because #991 showed it could not be both sound and usable (128 false errors in the
  compiler from the sound data-flow version alone). Months, and a proof obligation over aliasing.

### Option B: opaque tainted text

No character or byte access to `Tainted` at all: no `at`, no positional `slice`, no byte loops.
Decomposition only through declared parsers and validators (to an integer, an enum, a validated
identifier, a match against a fixed pattern, a split on a literal separator) or escapers. Every
scalar derived from `Tainted` stays labelled: `Tainted int`, `Tainted bool` (spelled in section 6),
part of the type, so no analysis is needed to track it.

- **Closes:** V1 directly (no byte access), and makes V2, V3 and V4 *visible* (the scalar is
  labelled), but labels alone forbid nothing: `if (n == 60) { println("<"); }` with a labelled `n`
  is still accepted unless a rule says what a labelled condition may not do. V5 and V6 likewise.
  Bytes-as-scalars disappear from application code; the channel moves to whole values.
- **Rejects:** every byte loop over `Tainted` outside the standard library. Census (section 5):
  148 `at` and 113 `len` sites in 33 files, of which 11 are libraries and the compiler and the rest
  tests and tools.
- **Compiler and library:** the decoders (`lib/std/utf8.cap`, `encoding.cap`, `text.cap`,
  `num.cap`, `regex.cap`, `lib/shackle/cbor.cap`, `lib/shroud/wayland_wire.cap`) and the
  compiler's lexer and excerpt renderer *are* byte-level decomposition; they must keep `at`, so B
  needs a boundary: byte access only in declared decoder modules, as the transport builtins are
  private to `lib/net/` today (SINK-TYPES-V0.1 §6, limit 2).
- **CCAM:** `bytes_at` and `bytes_len` of tainted bytes give labelled integers (the integer-label
  option of Q-L6); `bytes_at` on tainted bytes is permitted only in functions that carry a decoder
  mark.
- **Cost:** moderate. A type qualifier on scalars, checked locally like `Tainted` itself; signature
  changes in the decoders; no whole-program analysis.

### Option C: a sink-local rule

A sink may not be reached, and a literal may not be joined into a sink type, under control that
depends on a labelled scalar. Comparisons of whole tainted values against fixed text, and the
presence bit of a validator, count as declassified decisions.

- **Closes:** V1, V2, V3 at the sink itself. Alone, it misses V6 (the literal is written in a
  callee, unless callees are checked under the caller's control) and V7 (an early exit makes the
  rest of the function input-dependent without enclosing it), and it misses literals stored under
  the branch and sunk outside it (`if (b == 60) { s = s + "<"; } ... stdout_write(out, s);`). Each
  of those needs part of A's machinery. And whole-value comparisons reopen V1 if positional slicing
  stays: `if (t.slice(i, i + 1) == "<")`.
- **Rejects:** precise-tracker census: 1 sink site in 1 file (the accepted provenance test above);
  2 files if whole-value comparisons were not declassified.
- **Compiler and library:** little, *as long as* labels on scalars are as weak as today's derived
  marks, which do not survive the token list, so the code generator is never reached. With sound
  labels it rejects the compiler like A.
- **CCAM:** an output (and `bytes_lit` into a typed text) under a `branch` on a labelled integer is
  rejected; needs integer labels (Q-L6) and a local pc.
- **Cost:** low on today's tracker, but today's tracker is the unsound analysis S0 deletes; on sound
  labels the cost is B's.

### Option D (recommended): B and C together, with a repetition rule and a decoder boundary

Labels in the type (B) make the sink-local rule (C) sound without a data-flow analysis; a pc rule
restricted to *literal text* keeps ordinary data output writable; and a decoder boundary admits the
compiler and the standard library by name, as a short audited list. Section 6 states the rules;
the summary here is in the same form as A to C.

- **Closes:** V1 to V7 in application code, and every unbounded rebuilding (section 3) outside the
  decoder modules. What remains is the program-text-bounded choice of section 3 and the decoder
  list, both stated in section 6.4.
- **Rejects:** the census in section 5: byte access in 22 non-decoder files (tests and tools,
  mostly by design: they test byte access or are tools that should call `lib/std/text`); literal
  text under labelled control in 5 non-decoder files on the precise tracker (the provenance test,
  `tests/fs/fs_list.cap`, a route-label reject test, `tools/fmt.cap`, `tools/native_check.cap`). Ordinary output in
  loops over input stays writable: `println(line)` and `println("> " + line)` are allowed
  (repetition, section 6.2), and messages chosen by validator presence (`if (let p =
  validate_range(...)) { ... } else { println("bad port"); }`) are decisions.
- **Compiler:** the lexer and the diagnostic excerpt renderer are decoder modules; token kinds and
  operator text leave the lexer as decisions; numbers leave as labelled integers and are written
  into generated code only as integer holes (digits; the Q-L6 argument accepted for
  `int_to_bytes`). The parser, checker and code generator branch on decided values and are
  unchanged. The `ch == 92` re-encoding loop in `compiler/ast.cap` moves into the decoder or
  becomes `escape_log`.
- **Library:** the seven decoders above declare themselves decoders; their exported results are
  decisions (enums, presence bits, decided lists) with labelled leaves. A test fails if a decoder
  exports an injective byte decision (section 6.4).
- **CCAM:** integer labels (Q-L6 option a); a local pc per function, computed from `branch`
  conditions; output and typed-text `bytes_lit` refused under a labelled pc; a `decide` instruction
  that only decoder-marked functions may use; per-function pc-safety summaries, re-checked by the
  validator. Q-L7 becomes a rule, and CCAM and the language agree again.
- **Cost:** B's qualifier, plus a syntax-directed region check per function with a bottom-up
  summary of which functions may be called in a labelled region. No alias analysis. Estimated as a
  stacked series of the size of the `const`-parameter work (section 8).

## 5. Census

**Method.** A throw-away checker pass (153 lines, on a local copy of `compiler/checker.cap`, not
part of this pull request) ran after the laundering fixpoint, using its "derived" facts as the label
of scalars, and walked every function and test with a pc of *none*, *whole-value* (a condition that
mentions a `Tainted` value but no derived scalar) or *scalar*. It entered callees whose integer or
Boolean parameters receive derived values, three rounds deep. It reported: byte access (`at`) and
`len` on `Tainted`; validator integers; and, under a labelled pc, sink calls, text-type joins,
string writes and pushes, text returns, and literal text passed to a user function. Each of the
1,360 `.cap` files under `tests/`, `lib/`, `examples/` and `tools/` was checked on its own, and the
compiler as one program. 444 files and the compiler type-check standalone; the other 916 are
almost all `tests/reject` (522) and `tests/diagnostics` (245), which fail by design, plus files
that need their importer. Sites are counted once even when several programs import the file.

**Caveat.** The derived facts are those of the analysis #991 showed unsound: they are lost across
the token list, the parser and most aggregates. So the scalar-pc numbers are a *lower bound* for
options A and C on sound labels. The upper bound for A on the compiler is structural: every node
descends from source bytes, so every diagnostic and every emitted line is under labelled control.

| Measure | Sites | Files | Where |
|---|---|---|---|
| `at` on `Tainted` (B) | 148 | 18 | lexer 28, `wayland_wire` 25, `encoding` 20, `text` 19, `cbor` 12, `utf8` 8, `tools/native_check` 7, tests |
| `len` on `Tainted` (B, if `len` is removed rather than labelled) | 113 | 31 | `text` 20, `cbor` 10, lexer 9, `tools/fmt` 9, `utf8` 8, tests |
| B, any of the two | 261 | 33 | 11 libraries and compiler files, 22 tests and tools |
| sink under scalar pc (C, strict) | 1 | 1 | `tests/accept/provenance_binding_identity.cap` (the attack itself) |
| sink under any labelled pc (C without declassified comparisons) | 2 | 2 | adds `tools/fmt.cap:667` (`println(path)` under `if (out == src)`) |
| literal text under scalar pc: joins, writes, returns, literal arguments (D's region rule) | 84 | 8 | lexer 37 (`lex_op`, `invisible_name`, `credential_format`), `cbor` 19, `tools/fmt` 14, `tools/native_check` 9, `compiler/ast.cap` 2 (excerpt renderer), 3 tests |
| everything above under any labelled pc (A on today's tracker) | 101 | 10 | adds `tools/inventory.cap` (15), `tools/fmt.cap:667`, `compiler/main.cap` (1) |
| validator integers (V2 sources) | 13 | 11 | tests, `lexer`, `chronometer` |
| A on sound labels, compiler alone | ~550 | 4+ | 400 diagnostics in `checker.cap`, 152 `emit` sites in `codegen.cap` and `native.cap`, and the lexer |

**Reading.** Few programs on `main` hold input as `Tainted` long enough to branch on it: most
consume `args()` (`List<string>`, until D3 makes it `List<Tainted>`) or decode through the
libraries. So the real cost falls on the decoders, which every option except A-with-declassifiers
must treat specially, and on the compiler under A. Under D, the decoders and the compiler front end
change their signatures; outside them, the census finds three non-test files (`tools/fmt.cap`,
`tools/native_check.cap`, `tools/inventory.cap`), all tools with hand-written byte scanners that
`lib/std/text` already covers (`tools/inventory.cap` branches only on whole values, which D treats
as decisions). When D3 lands, every program that reads its arguments joins the
population; the rules of section 6 are designed so that the ordinary forms (print a part, validate
then branch on presence) stay legal.

**Representative rejections.**

```java
// compiler/lexer.cap, lex_op: literal operator text chosen by source bytes (D: decoder; A: declassify)
if (c == op.at(0) && d == op.at(1)) { add_tok(lx, T_OP, op, 0); ... }

// compiler/ast.cap, source_excerpt: a hand-written escaper into LogText (D: decoder or escape_log)
if (ch == 92) { out = out + escape_log(src.slice(run, i)) + "\\"; ... }

// tools/fmt.cap: a byte scanner in a tool (D: use lib/std/text, or the tool becomes a decoder)
while (is_alpha(ch(s, s.pos)) || is_digit(ch(s, s.pos))) { s.pos += 1; }

// tests/accept/provenance_binding_identity.cap: the attack, accepted today (D: refused; the test
// moves to tests/reject with this proposal's rule as its expected error)
int item = input.at(0); if (item == 0) { println("input"); }
```

## 6. Recommendation: option D

The one-line rule: **text that input chooses is input.** A literal written under control that input
decides is not trusted program text; it may reach a sink only as `Tainted` data, which every sink
encodes or refuses.

### 6.1 Labelled scalars and opaque text (from B)

- **R1. Opaque text.** Outside decoder modules (6.3), `Tainted` has no `at`, no indexing and no
  positional `slice`. Decomposition is by declared operations only: validators and parsers
  (`validate_int`, `validate_range`, `validate_ident`, `validate_path`, `parse_enum`), `regex_match`
  and `regex_search` with a constant pattern, `text_split` on a literal separator, prefix, suffix and
  containment tests against literal text, and the escapers. `len()` stays, with a labelled result.
- **R2. Labelled scalars.** An `int` or `bool` computed from raw `Tainted` text (its length, a
  regex position, a decoder's byte, a comparison or arithmetic on any of these) has type
  `Tainted int` or `Tainted bool`. A validator's value is not `Tainted`: it carries the origin mark
  of decision 15 instead (amended 13 December 2026; see the amendments section). The label is part of the type: parameters, fields, returns and
  list elements say it, an unlabelled `int` never accepts a labelled one, and no analysis is
  needed to follow it. A labelled integer may be a bound SQL parameter, a size or a `run()` value
  position, and `print`/`println` write its digits as they stand. Turned into text in any other
  way (`int_to_str`, interpolation, `char_str`) it gives `Tainted` text (decision 11 of 13
  December 2026, amending I4: as a trusted `string`, the digits compared with fixed text were an
  unlabelled decision about the number, found by the adversarial tests of #1110).

### 6.2 Labelled regions (from C, restricted to literal text)

- **R3. Regions.** The body of an `if`, `while`, `for`, `match`, `&&`, `||` or `?:` whose condition
  has a labelled type is a *labelled region*, and so is the rest of a function or loop after a
  `return`, `break` or `continue` inside one (V7). A loop whose trip count is labelled (a loop over
  input parts, `while (i < n)` with a labelled `n`) makes its body a *repetition region*.
- **R4. What a labelled region may not do.** In a labelled region, no write to a variable, field
  or collection declared outside the region is allowed unless its type there is labelled
  (`Tainted`, `Tainted int`, `Tainted bool`), numbers included: `if (b == 60) { k = 60; }` would
  otherwise rebuild `b` in `k` (extended to numbers within decision 9, 13 December 2026, after the
  adversarial tests of #1110). And no literal text (a string literal, a `const`, or a value joined
  from them) may reach a sink, be joined into a text type
  (`Html`, `LogText`, `CsvText`, `CSource`, `JsonText`, `Arg`), be stored into a variable, field or
  collection declared outside the region, or be returned, unless its type there is `Tainted`
  (`taint("...")` says "this text was chosen by input"). Computed data is unaffected: `println(x)`
  of a computed `x` is already encoded (S1) and stays legal. A function may be called in a labelled
  region only if its own body passes R4 when checked as a labelled region; this is a bottom-up
  summary over the call graph (V6), computed once per function, recursion taken as passing until
  shown otherwise.
- **R5. Repetition regions.** In a repetition region, literal output and joins at the region's own
  level are allowed: they repeat one fixed block, which section 3 shows is harmless when literals
  are closed under concatenation. But a decision taken *inside* a repetition region does not
  declassify (R6): its region is labelled, so per-element choice (`for each part: if (part == "<")
  { print("<"); }`) is refused. Writes to outer variables in a repetition region are labelled, so a
  counter that counted to an input value is labelled afterwards (V4).
- **R6. Decisions.** The only unlabelled `bool` or enum computed from input is a *decision*: a
  comparison of a whole `Tainted` value with literal text; the presence bit of a validator or
  parser (`if (let p = validate_range(t, 1, 65535))` decides; `p` stays labelled); `parse_enum(t,
  [literal table])`; and `regex_match(...).matched()` for a constant pattern. A decision outside any
  labelled or repetition region yields an unlabelled result, and literal output under it is allowed
  (one choice per decision point: section 3's bounded case). Inside a labelled or repetition region,
  a decision is labelled like any other comparison.

### 6.3 The decoder boundary

- **R7. Decoders.** A module declared a decoder (a `decoder` marker on the file, permitted only
  under `lib/std/`, `lib/net/`, `lib/shackle/`, `lib/shroud/` and `compiler/`, and listed in the
  audit, as transport builtins are today) may use `at` and positional `slice` on `Tainted`, and its
  decisions declassify inside repetition regions: that is what a decoder is. Its exported results
  are decided structures with labelled leaves: `List<Token>` whose `kind` is an enum, whose text is
  `Tainted` or a validated identifier, and whose numbers are `Tainted int`. The compiler's lexer and
  excerpt renderer, and the seven library decoders named in section 4, are the initial list.
  **Unmarking (decision 10, 13 December 2026).** An audited decoder, identified by the pinned
  SHA-256 of its text (not its path), may turn a `Tainted int` or `Tainted bool` it decoded into an
  unlabelled number with `unmark()`; never text or bytes. Every site is counted in the audit and
  held under a ceiling in CI. An unmarked number stays input for the laundering analysis and for
  R4, and a decoder's decisions do not declassify unmarked values inside a loop whose trip count
  comes from input (#1110).

### 6.4 What stays open, stated plainly

1. **Choice bounded by program text** (section 3). A program with *m* decision points outside any
   repetition region can reproduce *m* attacker-chosen symbols from the literals it spells out,
   for example a 256-way `if` chain over `parse_enum(t, [...])` written out once. It cannot repeat
   the choice per element of the input, so it cannot rebuild input of unbounded length. This form
   cannot be closed without forbidding all output that depends on any decision about input (every
   error message), and it is not laundering: the program's whole output language is in its text.
   A cheap partial bound is possible and is decision I7: refuse a `match` or `if` chain with more
   than a fixed number of arms (say 64) over a single decided value outside decoders.
2. **The decoder list.** A decoder's declassification is trusted, like a constructor (SINK-TYPES
   §6, limit 1). The rule that keeps it honest is enforced by a test, as S6 enforces the sink
   inventory: no decoder exports an injective decision on bytes (an enum or table with one
   alternative per byte value, or per code point), and every decoder is named in the audit. The
   compiler, by being a compiler, is a decoder whose output is chosen by its input at token
   resolution; that is its purpose and limit 3 of SINK-TYPES ("influence remains") covers it.
3. **Timing and termination**, excluded as in S6, and **confidentiality** of `Secret`, reviewed
   separately.

### 6.5 Why not the others

A is sound but returns to whole-program data-flow analysis, which S0 abandoned on evidence, and
still needs declassifiers whose placement it cannot constrain. B alone labels without forbidding.
C alone is either unsound (today's tracker) or B in disguise (sound labels) and misses V6 and V7.
D keeps every rule local to a function or to a type, as the sink types do, so the claim stays a
type-soundness argument rather than a data-flow fact.

## Amendments of 13 December 2026

Recorded in `docs/architecture/DECISIONS-2026-12-13.md` (#1094), after the adversarial tests of
#1110. The text of R2, R4, R7 and I4 above has been corrected in place to match.

- **Decision 10:** an audited decoder may unmark a `Tainted int` or `Tainted bool` it has decoded,
  never text or bytes. Decoders are identified by the pinned SHA-256 of their text, not by path.
  Every site is counted, and CI holds the count under a ceiling that only a reviewed change may
  raise. The per-byte test and R4 still apply to the unmarked number.
- **Decision 11** (amends I4): converting a labelled number to text (`int_to_str`, interpolation or
  any other conversion) gives `Tainted` text; `print`/`println` still write its digits as they stand.
- **R4 extended to numbers** (recorded for review, within decision 9): R4 covers every write to a
  variable outside the region under input-decided control, numbers included. A decoder's declared
  decisions do not declassify unmarked values inside a loop whose trip count comes from input.
- **Decision 15, an origin mark** (15:50): text and values computed from input carry a "came from
  input" mark separate from `Tainted`. Validators and escapers remove `Tainted` but keep the mark,
  and it flows through anything computed from the value (joins, slices, interpolation, derived
  numbers) and, under R4, through writes made under control it decides. A comparison of marked
  text is a decision about input: it does not declassify inside an input-counted loop (I5), and
  R4 governs what is written under it. No validator is exempt. This closes
  `validate_ident(part) == "lt"` and `escape_json(part) == "\\u003c"` inside a loop over the
  input's parts, which R4 alone did not see (found by the adversarial work on #1110), and it
  carries decision 14b and 14c (an unkeyed digest of marked data is compare-only). The checker
  enforces 14b in the full wording of 14 December, as David chose on 27 December 2026: everything
  derived by arithmetic, a byte's value or a digest (docs/SPEC.md, "What is computed from input
  may only be compared").
  - *Order counts as a comparison* (recorded for review). R2 of CCAM-V02-M-AMENDMENT-1 names equality, and
    CCAM-V02-LABEL-STEP section 4 would refuse `<` on a derived value because an order reveals more. In the
    source it is allowed: `(h & 1) == 1` tells by equality what `h >= n` tells by order, so refusing it would
    stop ordinary limit checks (`used + n > limit`) and protect nothing.
  - *A validator or escaper takes a derived value, and what it gives is still derived*, where R1 has it refuse
    the operand. The digest reaches the outside in neither case.
  - *A derived place or key makes the answer derived* (recorded for review). Looking a computed digit up in "0123456789",
    in a list or in a map gives that digit back as the program's own text. It holds for text that input gave too, for
    the digits may be joined to it. The cost: a record that is kept under the plain digest of a token can be found but
    not shown; `seachest_cmac()` makes a key that has no such mark.
  - *A letter put back is input* (recorded for review). `taint_char(text_byte(t, i))` is a letter of `t` again. Without
    this a program could show nothing that had once been a list of bytes, such as what it had encrypted and opened: Bosun's Locker
    could never have shown a row. The checker keeps a mark of its own for such a number (`CH_BYTE`), which
    `taint_char()` turns back and everything else turns into a sum.
  - *What a program opens is derived if it seals a sum anywhere* (recorded for review). Otherwise sealing a digest and
    opening it again would have taken its mark off. If it seals input, what it opens is input still, so a sum
    made of that is derived.
  - *What is written through a picked record or collection is derived* (recorded for review). `cells[d].n = 1` marks the
    field in every record of the type, since fields have one mark for the program. A length stays unmarked.
  - *All maps of one type share the marks of their keys* (recorded for review), so that a map is followed under every
    name, at the price of a mark too many where one of two such maps has a derived key.
  - *The drawing library computes* (David, 27 December 2026: "Everything, but allow drawing"). The files of
    lib/shroud that the compiler pins compute with input without deriving; what they hand to a program that is
    none of them is derived, except the functions and records that `CH_PARSERS` and `CH_RECORDS` in the checker
    name. A value that is derived already stays so inside them, so a digest cannot be drawn.
  - *The counting type* (David, 27 December 2026: "Add a counting type"). `lib/std/count.cap`, pinned the same way,
    adds and takes away, and its text may leave the program. It has no other arithmetic, and a `Count` made of a
    derived value is derived. Accepted with it: a determined author can build a scramble of numbers, though not of
    letters, from many additions, comparisons and moves of decimal digits.
  - *Actors* (recorded for review). A message is followed as a call of the behaviour that handles it. What a `start_`
    function or `set_exit_status()` is given has left the program, and what `reply_to()` is answered with has the marks
    that the waiting builtin's answer has. The time is unmarked, but for the answer of a timer that input set.
  - *Open*: a value rebuilt from such yes-or-no answers (limit 1 of section 6.4), even by counting up to it in a
    loop, and the length of a text cut at a computed place.
- **Unmarking needs a whole pinned program** (recorded for review, narrowing decision 10):
  `unmark()` is allowed only when every file of the program is in the pinned set, in practice the
  compiler building itself, whose pins are computed from its own sources when it is built. Any
  other program, even one that includes an exact copy of a decoder, gets no unmarking.
- **Decision 16, the pinned compiler is one audited decoder** (15:55): when every file of the
  program is in the compiler's pinned set, every file counts as an audited decoder, so the
  compiler's own decisions about its source declassify, including on origin-marked text and
  unmarked numbers inside loops counted by input. Only that exact program qualifies; copies of its
  files in any other program get nothing, and every program the compiler compiles is checked under
  the full rules.
- **Recorded for review, 13 December (after decision 16):**
  - No `unmark` in the lexer. Validators (`validate_int` and the others) return origin-marked
    values, not `Tainted` ones (this amends I3). The lexer reads literal values through
    `validate_int`, and the unmark ceiling stays 0.
  - The origin mark is type-level: a marked value never converts to an unmarked one.
  - Decision 16's exemption for the compiler's own whole pinned program covers value flows
    (assignments, fields, parameters) as well as decisions. Ordinary programs get the full
    type-level rule.
  - Other repository programs that include compiler files beyond the audited decoders (the CCAM
    verification tests, coverage, lexdump, e2e_tree, the termination census,
    native_aggregate_cli, the LSP), and the compiler mutants of `tests/mutate_compiler.py`, get
    the decision-16 exemption only from the test toolchain (`capstanc-test`, #1085) under an
    explicit `--compiler-exemption` option. The option is refused with `--release`, and refused
    by the production compiler and the native drivers. If the LSP ships, its own whole program
    is pinned as a second production set.

## As built, 25 December 2026

What the compiler does, where it differs from or completes sections 6 and 8. Everything here is
**recorded for David's review** in the pull request that carries it; decisions he made earlier are
named. Where this section and section 6 differ, this section describes the code.

**The rules in the types.**

- A number, truth value or byte that comes from input has a labelled type (`Tainted int`,
  `Tainted bool`, `ByteInt`), and arithmetic and comparison keep the label. A plain value converts to
  a labelled one, never back. A `ByteInt` is always labelled: comparing one gives `Tainted bool`. A
  `Tainted int` converts to a `ByteInt`; a `ByteInt` converts to neither kind of `int`.
- A validator is how a labelled value becomes a plain one: `validate_int(int_to_str(n))` for a number.
- The size of a `List` or `Map` made of labelled values, and of `Bytes`, is labelled. A collection is
  not created with a labelled size. A write at a labelled position needs a collection of labelled
  values, and a labelled position selects only numbers, truth values and untrusted text (decision 19).
- What a validator or an escaper returns is plain text, and a number read out of it (`at()`, `len()`) is
  a plain `int`. A comparison of a whole `Tainted` value with fixed text is a plain `bool`, also when that
  value is the digits of a labelled number. So is the length of a list of structs that hold input, and that of `keys()` of a map. The
  origin mark below follows all of these; the types do not.
- An exported result may be the labelled form of an interface's `int` or `bool`. `main` returns a plain
  `int`. (Input can still choose a status, by a decision or by how far a loop got; a status is a whole
  output, see below.)
- `at()` and `slice()` on `Tainted` need a pinned decoder (R1). Other programs use `text_byte()` and
  `text_part()` of `lib/std/text.cap`, which give a `Tainted int` and `Tainted`.

**Regions and repetition (R3 to R6, decision 15).** `check_choices()` in `compiler/checker.cap`
replaces `check_laundering()`. Where control repeats (in a loop, in a function called from one, in a
recursive function, in a function that two places call), a literal that the sink's encoder would have changed is not written, returned,
stored or joined into a text type under a choice that input made. "Input made the choice" is the
origin mark of decision 15: it is on every value of an input type and on everything computed from one,
through validators, escapers, fields, collections and results, and on what is written under such a
choice. The analysis covers the whole program and keeps one mark for each variable, field, result and
collection. It is built to refuse more than it must rather than less, and an independent review on
25 December found eight ways it did not, a second five more, and a third five, a fourth two, and a fifth none in the compiler's rule ("What the reviews found", below). It is not a second type: a marked
`string` still has type `string`, so decision 15's note "a marked value never converts to an unmarked
one" holds in the analysis and not in the types.

**What is not refused.** R4 above forbids every literal and every unlabelled number written under a
labelled choice. The code is narrower, on purpose: only a literal that the encoder would change, because
one it leaves alone reads the same whoever chose it (letters, digits, `_` and spaces, for
`stdout_write()` too, which has no encoder; for a log line also punctuation and every letter of every
script that `escape_log()` keeps, which `tests/implicit_flow/letters.py` compares over all of Unicode); and numbers are followed by the origin mark, not refused.
Input may also choose, again and again, which **whole outputs** are made: lines of `println()`, files,
commands, the exit status, complete `Html` elements. A program that prints a line for some inputs and
none for others does this, and nothing in it can be told apart from a program that means to.

**The bound.** Outside repetition input chooses once at each place in the program's text. For a branch that
is one of the literals written there. For a number, such as the input's length or how far a loop got, it is
one of the texts that the program computes from that number alone: a program may lay out the bits of a
line count as line breaks and letters, and print the result once. David accepted this on 26 December 2026. What it can say grows
with the logarithm of the input's length for each such place (20 symbols take a million lines), not byte
for byte, as the rule's "one choice" (R5) allows; it is a property of the rule, not a gap in the code.

**What the reviews found.** The first review: eight ways past the first form of `check_choices()`, each now a test: an arm
that may `continue` counted as one that ends the loop; writing through a reference that input chose;
taking out an element that input chose; the values bound by a `match`; a chain of functions that each
call the next twice; fixed text handed on by a generic container of an audited file; and a file or
directory used as a note to self. (`tests/reject/choice_arm_continue.cap`, `choice_which_*.cap`,
`choice_removed_*.cap`, `choice_payload_*.cap`, `choice_call_tree.cap`, `choice_file_note.cap`,
`tests/implicit_flow/library.py`.) The eighth, files with numbered names whose content input chose, is
the case of whole outputs above.

The second review found five more. In each the literal is one the encoder leaves alone or stands where
nothing repeats, and the text is still built:

1. **A literal replaced by another.** `string c = "<"; if (bit) { c = "a"; } out = out + c;` writes only
   `"a"` under the choice. The mark is now on the value as well: a variable, field, element or result
   that input may or may not have written, in repeated code, holds *picked* fixed text, and picked fixed text that the
   encoder would change is not joined, stored or returned as text in repeated code, nor written by
   `print()`, `println()` or `stdout_write()` there. Adding to a text (`x = x + e`) is not a replacement.
   (`choice_overwritten_text.cap`, `choice_overwritten_print.cap`)
2. **A recursion that carries the text** in a constant or text parameter and adds a literal at each call.
   Fixed text added there under a choice is refused, also when two functions call each other in turn.
   (`choice_recursion_constant.cap`, `choice_recursion_text.cap`, `choice_recursion_in_turn.cap`)
3. **A policy's verdict.** `authorize` follows the body of the policy, as a call follows a function's.
   (`choice_policy_verdict.cap`)
4. **A handle opened or closed as a note to self.** Whether a host handle is still open is a value that
   can be marked. (`choice_closed_clock.cap`)
5. **A counter read in the arm that ends the loop.** It is input's there, not only after the loop.
   (`choice_last_counter.cap`)

The review also found a program that took the analysis exponential time; it is now linear in the nesting.

The third review found five more. Four are about how often something runs:

1. **What a loop did before its `break`.** Where a repetition holds a loop that input ends, input says on
   each run how many passes there are. So all that such a loop does is chosen, whatever stands before the
   `break`, `return` or condition that ends it, and what it leaves in a variable is picked. A `break` that
   the program's own test reaches only if input lets it counts as input's.
   (`choice_loop_before_break.cap`, `choice_loop_left_text.cap`, `choice_loop_skipped_end.cap`)
2. **A constant written in a loop.** That it was written says how far the loop got, in a field, an element
   or a payload, as in a variable. (`choice_loop_constant_field.cap`, `choice_loop_constant_element.cap`)
3. **A `return` in a loop that input may not enter** skips the rest of the function.
   (`choice_loop_return.cap`)
4. **Instances of a generic function** are counted together: a tree of them repeats as a tree of calls
   does. (`choice_generic_tree.cap`)
5. **Clocks.** What a clock answers counts as input: input can decide how long the program takes, and when
   a line arrives. (`choice_clock.cap`)

The fourth review found two more. **A literal inside a larger expression** of type `string`, such as
`$"{SEP}"` or `"\n" + int_to_str(n)`, lost its mark where it was picked, pushed, put in a payload or added
with `+=`; every string now keeps the marks of its fixed parts (`choice_literal_part.cap`,
`choice_literal_payload.cap`, `choice_literal_pushed.cap`). **A copy of a counter** was not late in the arm
that ends the loop (`choice_copied_counter.cap`). In CCAM, a slice of a literal lost the literal's mark.
Two `Bytes` compared with `==` gave a plain `bool`, now labelled (`bytes_equal_labelled.cap`).

The fifth review found no way past the rule. It found that `join()` of a list did not say how far the loop
that filled it got (closed), and the statements of this section that it corrected.

CCAM's validator already worked from the control-flow graph and refused 1 and 3 of the third review; it had the fault in 2.
**What this costs.** A loop that input ends, inside another, writes no separator of its own that the
encoder would change, and neither does a loop after a `continue` that input decides (skipping blank lines,
then writing records to standard output with their line breaks): write the record with `println()` or
`csv_row()`, or read the lines first. A program that picks between two fixed separators or brackets by looking at input,
and joins the one picked in a loop, is refused. It writes the join in each arm with text of its own type,
or decides outside the loop. `tests/implicit_flow/ordinary/pieces.cap` and
`scans.cap` hold ordinary ways of putting pieces together that must stay accepted.

**A rebuilt plain `string` gains nothing (S6; accepted by David, 26 December 2026).** `if (part == "<") { s = s + "<"; }` is accepted, because
no builtin that reaches outside takes a computed `string` as anything but data to encode.
`print`, `println` and `dir_write_log` encode it; every other one refuses it, `stdout_write` included,
which takes fixed text, a text type, `FileBytes`, or JSON assembled with `escape_json()`.
`tcp_send`, `udp_send` and `display_send` take `Bytes`, never text.
`tests/implicit_flow/sinks.py` lists every builtin and fails when a new one is not classified.

**No exemption by name or path.** The two transitional lists, of unmigrated files and of Seachest's
files, are deleted with the functions that held them. The compiler's own whole pinned program
(decision 16) is the only code that drops a label by value flow. The `unmark` ceiling is 0.
One thing remains by a file's exact text, as for a decoder: a compiler module, unchanged to the byte, may
read the bytes of untrusted text and quote them in the way it is written to, in whatever program holds it
(the language server and the native driver are such programs). `source_excerpt()` in `compiler/ast.cap`
quotes a source line with its backslashes single; a program that prints its result prints that.
`tests/implicit_flow/exemptions.py` keeps all three so.

**Decoders (I6).** A pinned decoder is allowed `at()` and `slice()` on untrusted text and nothing else.
The pinned set now includes the parsers of Shackle, Shroud and `lib/net/`, and four tools (the
formatter, the language server, the native-image checker and the inventory). A decoder's exports give
what they read with its label; `tests/implicit_flow/decoders.py` lists the exceptions, four in all, with
the reason for each.

**Seachest (decision 1 of 14 December, taken further; accepted by David, 26 December 2026).** Every byte list in Seachest is
`List<Tainted int>`, in its internals as in its services, so it needs no exemption. A decision loses its
label in one function, `sc_yes()`, which gives a verification's declared yes or no.
**This departs from the decision's wording in one respect:** it said that key imports and the plaintexts
and associated data of a seal stay program-owned, that is, plain lists. They take labelled lists here. A
plain-only import would accept a key only from the program's own text, a hard-coded key (CWE-321), and
refuse one read from a file.

**`trust()` is gone (S0).** No declaration makes input trusted. The name stays reserved, and using it is an
error in every build that says what to do instead.

**What a loop leaves behind.** A field, an element, a payload or a list's length that changes in a loop
input counts is, once the loop is over, a number that input chose, as a variable's is; so is one that a
function called from such a loop changes. The mark is kept with the field or the contents, which every
alias shares (`tests/reject/choice_count_*.cap`).

**CCAM (I8).** The validator has integer and boolean labels, the origin mark and the rule on choices
(`verification/ccam_m_labels.cap`, `verification/ccam_m_choices.cap`;
[CCAM-V02-VALIDATOR.md](../architecture/CCAM-V02-VALIDATOR.md) section 3c). It works on the control-flow
graph and shares no code with the checker. It does not check R1, which is a rule on modules, and it keeps
one mark for each field of a record type, so it may refuse a program that the checker accepts.

**Still open after this.** What section 6.4 lists, and the native runtime's own numbers. The HOL statement
of step 6 is separate work.

## 7. Decisions (accepted 13 December 2026 as recommended, I7 not adopted for now; decision 9)

| | Question | Recommendation |
|---|---|---|
| I1 | Replace S6's "close it at the sinks" with option D (section 6): text that input chooses is input? | Yes |
| I2 | Remove `at`, indexing and positional `slice` on `Tainted` outside decoder modules (R1)? | Yes; 22 test and tool files change, the tools to `lib/std/text` |
| I3 (amended 13 December) | Labelled scalars as a type (`Tainted int`, `Tainted bool`), with validators returning a labelled value and an unlabelled presence bit (R2, R6)? | Yes. This also answers CCAM Q-L6 (integer labels). Amended: validators return origin-marked values (decision 15), not `Tainted` ones; `Tainted int` stays the label on raw `at()`/`len()` results |
| I4 (amended by decision 11) | Does `int_to_str` of a labelled integer give `Tainted` (stricter), or a `string` of digits (S1's fixed text today)? | Was: `string` of digits. Amended 13 December 2026 (decision 11): any conversion to text gives `Tainted`; `print`/`println` still write the digits |
| I5 | Labelled and repetition regions with the literal-text rule R3 to R5, including early exits and callee summaries? | Yes |
| I6 | The decoder boundary R7: a `decoder` marker allowed only in `lib/std/`, `lib/net/`, `lib/shackle/`, `lib/shroud/` and `compiler/`, counted in the audit, with a test that no decoder exports an injective byte decision? | Yes |
| I7 (not adopted for now) | Bound the size of a decision table outside decoders (for example, at most 64 arms over one decided value)? | No for now: it narrows the bounded residual but does not close it, and it would refuse legitimate keyword tables. Revisit with the first real program that wants more |
| I8 | Mirror in CCAM: integer labels, local pc, refusal of output and typed `bytes_lit` under a labelled pc, `decide` only in decoder-marked functions; Q-L7 becomes a rule? | Yes, in the same release as the source rule, so the validator never refuses what the checker accepts |
| I9 | Move `tests/accept/provenance_binding_identity.cap` to `tests/reject` with the new error once the rule lands? | Yes: it is the attack, accepted |

## 8. Order of work, if approved

Each step is a small stacked pull request that leaves the tree compiling.

1. `Tainted int` and `Tainted bool` in the checker, both backends, stage 0 and SPEC, with the
   validators' new result types (I3).
2. The `decoder` marker and the audit entry; mark the seven library decoders and the compiler's
   lexer and excerpt renderer (I6).
3. R1: remove byte access outside decoders; migrate the tests and the three tools (I2).
4. R3 to R6: the region check and the callee summary; move the provenance test (I5, I9).
5. CCAM: integer labels, pc, `decide`; Q-L7 closed (I8).
6. The decoder-export test, the atlas wording for CWE-20 and CWE-117, and the HOL statement next
   to the sink-type theorem: no literal reaches a sink under a labelled pc outside a decoder.

## 9. Prior art

- Dorothy Denning and Peter Denning, "Certification of Programs for Secure Information Flow",
  *Communications of the ACM* 20(7), 1977: the pc label and implicit flows.
- Dennis Volpano, Geoffrey Smith and Cynthia Irvine, "A Sound Type System for Secure Flow
  Analysis", *Journal of Computer Security* 4(2-3), 1996: implicit flow as a type system.
- Andrew Myers, "JFlow: Practical Mostly-Static Information Flow Control", POPL 1999, and the Jif
  language: labels in types, with explicit declassification.
- Andrei Sabelfeld and David Sands, "Declassification: Dimensions and Principles", *Journal of
  Computer Security* 17(5), 2009: what is released, by whom and where, which section 6 answers with
  "decisions, at decision points, decoders only for repetition".
- Aslan Askarov, Sebastian Hunt, Andrei Sabelfeld and David Sands, "Termination-Insensitive
  Noninterference Leaks More Than Just a Bit", ESORICS 2008: why loops over input are the dangerous
  amplifier, and why R5 targets repetition rather than single decisions.
