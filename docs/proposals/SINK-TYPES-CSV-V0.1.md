# CSV fields and rows v0.1: adjacency is not text

**Status: design accepted by David on 9 December 2026 (19:40 AEDT, in conversation), with the
decisions recorded in section 6, and implemented as section 7 describes** (checker, C backend,
native backend, stage 0, both runtimes, the migration tool, tests). Sections 1 to 5 are the design
as it was reviewed; where they differ from sections 6 and 7, those govern. It is stacked on
`lane/language/sink-stack` so that the stack is not delayed by it. Coordination issue:
[#1033](https://github.com/DavidFernee/Capstan/issues/1033). It follows the sink types
([SINK-TYPES-V0.1.md](SINK-TYPES-V0.1.md), section 3.2) and uses the method of
[CSOURCE-V0.2.md](CSOURCE-V0.2.md): where a spelling rule had ways round it, the rule moves into the type.

## 1. What is wrong

`CsvText` is one type for three different things: a field, a row and a file. A value is made by
`escape_csv()` or from fixed text, and the two join freely:

```java
CsvText row = escape_csv(a) + "," + escape_csv(b) + "\n";      // intended
CsvText bad = escape_csv(a) + escape_csv(b);                   // refused today, by spelling
CsvText f(CsvText x, CsvText y) { return x + y; }              // accepted: "a""b" is the one field a"b
CsvText g(CsvText x) { return x + "x"; }                       // accepted: "a"x is not a field at all
CsvText h() { return "=cmd()|x,"; }                            // accepted: fixed text is a formula cell
```

The one rule that keeps fields apart (`tokens_apart()` in `compiler/checker.cap`) reads one spelling:
two `escape_csv()` calls next to each other in one expression. A result kept in a variable, returned
from a helper, stored in a field or a list element and joined later is not seen. That is the defect
`CSource` had before v0.2, and the same routes round it exist. David has classified it as a defect,
not a limit: **two fields next to each other, and a field next to text, must not be expressible.**

## 2. The rule, as a programmer reads it

Three types, each with exactly one way to make it, and no text between them:

| Type | What it is | The only way to make one |
|---|---|---|
| `CsvField` | one field, quoted | `escape_csv(t)` |
| `CsvRow` | one record, with its line break | `csv_row(f1, f2, ...)`, one or more `CsvField` |
| `CsvText` | zero or more records | `""`, a `CsvRow`, `CsvText + CsvRow`, `CsvText + CsvText`, `join(List<CsvRow>, "")` |

```java
CsvRow header = csv_row(escape_csv("name"), escape_csv("total"));
CsvText out = header;
for (...) { out += csv_row(escape_csv(name), escape_csv(int_to_str(n))); }
if (!write_csv_file("report.csv", out)) { ... }
```

- `+` is not defined on `CsvField`, with anything: not with another field, not with fixed text, not
  with `CsvText`. The comma between two fields is written by `csv_row()` and by nothing else.
- Fixed text is not CSV. `CsvText t = "a,b\n"` and `row + "\n"` are refused (CWE-116); the only
  literal that converts is `""`, the empty `CsvText`. A header cell is `escape_csv("name")`.
- `write_csv_file(path, data)` takes `CsvText` (a `CsvRow` is one). It does not take a `CsvField`.
- A number is a field through `escape_csv(int_to_str(n))`. See choice C5.

## 3. Every choice, and why

**C1. A field is always quoted, as now.** `escape_csv()` keeps its bytes: `"`, the field with each
`"` doubled, `"`. A quoted field may hold commas, quotes and line breaks, so no separate rule is
needed for them, and RFC 4180 readers accept quoted fields everywhere. The alternative, quoting only
when needed, saves bytes and adds a decision that can be wrong.

**C2. Formula neutralisation stays in `escape_csv()`, with the present list.** A field whose first
byte after leading spaces is `=`, `+`, `-`, `@`, tab, CR, LF, VT or FF, or the full-width forms of
`= + - @`, gets `'` inside the quotes (`cap_csv_formula_prefix()` in `runtime/capstan_rt.h`,
`rt_escape_csv` in `lib/native/rt.cap`, `b_escape_csv` in stage 0). This is the usual CSV-injection
rule (OWASP) with the locale forms added. No change to the runtime: the three implementations
already agree and are tested. The cost, known and accepted: `-5` is written `'-5`. See C5.

**C3. Fixed text is not a source.** This is the difference from every other text type, and it is
deliberate. For `Html` or `CSource` the fixed text is the grammar and the constructors fill holes in
it. In CSV the grammar is two bytes, `,` and the line break; if a programmer may write them, the
programmer may also write a field without quotes, a formula, or text next to a field. Taking fixed
text away costs one call per header cell and removes the whole class. Section 3.2 of
SINK-TYPES-V0.1 ("fixed text, and the type's encoder") therefore has an exception for CSV, to be
stated there.

**C4. `csv_row()` is a builtin with any number of arguments, not `join()` of a list.** A row must
have at least one field (a row of none is an empty line, which readers treat differently), and the
count is known where the row is written. The checker lowers `csv_row(a, b, c)` to the existing
operations (`a + "," + b + "," + c + "\r\n"` on the runtime's strings), so **the C runtime, the
native runtime and stage 0 need no new function**, and the three back ends cannot disagree on it.
A row built from a list whose length is not known until run time is `csv_row_of(List<CsvField>)`;
that needs a run-time check for the empty list and is left out of v0.1 unless it is asked for.

**C5. Numbers.** `escape_csv(int_to_str(n))` is right for a non-negative number and writes `'-5`
for a negative one, which a spreadsheet shows as text. Two ways out, and I recommend the first:
(a) `csv_int(n)` → `CsvField`, written unquoted digits with a leading `-` allowed, because an `int`
cannot be a formula; (b) nothing, and document it. (a) is one more constructor and one line in each
runtime, or a checker lowering to `int_to_str()` typed as a field.

**C6. The line break is CRLF.** RFC 4180 says CRLF; every reader in use accepts LF as well.
`csv_row()` writes `\r\n`. Today's programs write `"\n"` by hand, so the bytes of existing output
change. If byte compatibility matters more than the RFC, choose LF; it is one constant.

**C7. Representation: the three types are one type kind.** `CsvField` and `CsvRow` are `TY_CSV`
with a name the program cannot write, as `CChunk` is `TY_CSRC` with one (`compiler/ast.cap`). No
new kind number, no change to the code generator, the native tables or the runtime; `mangle()` and
`type_str()` get the two names, and the reserved-name list gets them the way it got `CChunk`
(written out beside `Url`, since the derivation asks each kind with an empty name).

**C8. `CsvText` keeps its name and narrows its meaning.** Renaming it (`CsvFile`) would be clearer
and would break every program twice. It stays, and means "records".

**C9. Compatibility: this is a breaking change, on purpose.** Every program that writes
`escape_csv(a) + "," + escape_csv(b) + "\n"` stops compiling, with a diagnostic that shows the
replacement (`csv_row(escape_csv(a), escape_csv(b))`). There is no period in which both are
accepted: the old form is the defect. `tools/migrate/` can rewrite the common shape mechanically.

**C10. What is not promised.** That the file means what the reader expects: column count, a header
that matches, a dialect that uses `;`. Those are the program's logic. And the reading side
(`CsvText` from input) is not part of this.

## 4. Why it is sound

Every `CsvField` value is an `escape_csv()` result (or `csv_int()`), because nothing else has the
type and nothing converts to it. `+` is undefined on it, so a field's bytes reach output only
through `csv_row()`, which puts `,` between two fields and a line break after the last. Every
`CsvRow` is therefore `field ("," field)* CRLF`. `CsvText` is built only from rows and other
`CsvText`, so it is `row*`. `write_csv_file()` takes only that. No rule reads a spelling, so there is
nothing to route round: helpers, generics, fields, lists, optionals and closures carry the type.
The argument is three lines because the grammar is.

## 5. What changes, file by file

- `compiler/ast.cap`: two names for `TY_CSV`; `type_str()`.
- `compiler/parser.cap`: `CsvField`, `CsvRow`.
- `compiler/checker.cap`: `escape_csv()` returns `CsvField`; `csv_row()` (argument types, the
  lowering); `+` and `+=` rules for the three; fixed text refused for all three but `""` to
  `CsvText`; `write_csv_file()`; `mangle()`; reserved names; `tokens_apart()` and `token_call()`
  for CSV are deleted (the type carries the rule). Nothing after the laundering section changes
  unless `texty_type()` must tell the names apart (it need not: all three are text lookup results),
  so the Lean fixture and `InjectionTextKind.csv` stay as they are.
- `bootstrap/capstan0.py`, `runtime/capstan_rt.h`, `lib/native/rt.cap`, `compiler/native.cap`,
  `compiler/codegen.cap`: no change with C4 and C5(b); one function each with C5(a) as a runtime
  constructor.
- Tests: the 40 `tests/reject/*csv*` programs are kept; about half pin the diagnostic "pass it
  through escape_csv()" for fixed or computed text meeting `CsvText` and get the new text. New
  reject tests, one per route the type closes: a helper, a generic identity, a field, a variable,
  two variables, an optional, `+=`, a list element, a closure, an interpolation, fixed text before
  and after a field, a field to `write_csv_file()`. `tests/accept/text_types.cap`,
  `contextual_output_sinks.cap`, `csv_compound_assignment.cap` and `csource_separated.cap` are
  rewritten to `csv_row()`; their expected output changes only by C6.
- `tests/cwe/atlas.py`: nine attempts use `escape_csv()`; they are rewritten, the verdicts should
  not change, and `tools/k0/study.py` must be re-run (CLAUDE.md).
- `tools/fmt.cap`, `tools/inventory.cap`: the type-name lists.
- `docs/SPEC.md` (the three rows, `+`, "Text types", the builtin table), `SINK-TYPES-V0.1.md`
  section 3.2 (the exception of C3), a changelog fragment.

## 6. Decisions (David, 9 December 2026)

David accepted all five as recommended by the review session, which differs from this document's
first draft on the fourth.

| # | Question | Decision |
|---|---|---|
| 1 | C3: is fixed text CSV | No. Fixed text is not CSV at all; the only literal that converts is `""`, the empty `CsvText`. |
| 2 | C5: negative numbers | `csv_int(n)` returns a `CsvField`: unquoted digits, a leading `-` allowed. |
| 3 | C6: the line break | CRLF (RFC 4180). The bytes of existing output change. |
| 4 | C4: a row whose length is known only at run time | In v0.1: `csv_row_of(List<CsvField>)` returns `CsvRow?`, none for an empty list, so there is no run-time stop and an empty line cannot be written through it. |
| 5 | C9: compatibility | No period in which the old form compiles. The diagnostic shows the replacement and `tools/migrate/` rewrites the common shape. |

Where sections 3 and 5 above say `csv_row_of()` is left out, or that the runtimes need no change,
decisions 4 and 2 govern: `csv_row_of()` is part of v0.1 and `csv_int()` is a constructor.

## 7. As implemented

What the compiler does, where it differs from or adds to sections 2 to 5.

- **Three types, one kind.** `CsvField` and `CsvRow` are `TY_CSV` with a name no declared type can
  have (`compiler/ast.cap`); `CsvField`, `CsvRow` and `CsvText` are reserved type names, and
  `csv_int`, `csv_row` and `csv_row_of` are builtin names (CWE-694). A `CsvRow` is assignable to
  `CsvText` (and to `CsvText?`); nothing else converts in either direction.
- **`+` and `+=`.** `+` takes `CsvText` and `CsvRow` operands, in any combination, and gives
  `CsvText`. With a `CsvField` on either side, or with a `string` (fixed or computed, the empty
  literal included), `Tainted`, a number, `Bytes` or another text type beside any CSV type, it is
  refused. `+=` adds a `CsvText` or a `CsvRow` to a `CsvText`, and nothing to a `CsvRow` or a
  `CsvField`. An interpolation is a join with fixed text, so no CSV value stands in one.
- **Fixed text.** The one literal that converts is `""`, to `CsvText` (and `CsvText?`), wherever a
  value meets the type. It must be the literal: a `const` holding `""`, a constant parameter and
  `"" + ""` are refused, so the rule reads no values.
- **`csv_row(f1, ..., fn)`**: at least one argument, each exactly a `CsvField`. The checker lowers
  it to two operations no source text can name, `"CsvRow.end"("CsvRow.sep"("CsvRow.sep"(f1, f2),
  f3))`, which both back ends compile as runtime calls (`cap_csv_sep`, `cap_csv_end` in
  `runtime/capstan_rt.h`; `rt_csv_sep`, `rt_csv_end` in `lib/native/rt.cap`). This differs from
  C4, which lowered to string concatenation: a `+` on fields would then exist in the checked
  tree, and anything that checks a tree twice would have to be told it is allowed. Stage 0 has
  `b_csv_row(*fields)`.
- **`csv_row_of(List<CsvField>)` → `CsvRow?`** (decision 4) and **`csv_int(n)` → `CsvField`**
  (decision 2) are runtime constructors in all three implementations. The runtimes stop
  (CWE-682) if they are handed an empty field, which no checked program can produce.
- **`join()`**: a `List<CsvRow>` with the literal `""` as separator gives `CsvText`. A
  `List<CsvField>` is refused with a pointer to `csv_row_of()`, and a `List<CsvText>` is refused.
- **No methods.** None of the three has `len()`, `at()` or `slice()` (a slice could cut a record
  from its line break), none is compared, printed or passed to an escaper other than
  `escape_log()`, and `bytes_of_text()` takes them, because no sink accepts `Bytes`.
- **`tokens_apart()` is deleted**, and `token_call()` knows only the `CSource` constructors.
  Nothing after the laundering marker of `compiler/checker.cap` changed; the Lean source pin
  passes unchanged.
- **Migration.** `python3 -I tools/migrate/csv_rows.py file.cap ...` rewrites
  `escape_csv(a) + "," + escape_csv(b) + "\n"` (any number of fields, `"\n"` or `"\r\n"`) to
  `csv_row(...)` and lists every other join beside `escape_csv()` for the hand.
  `tools/inventory.cap` was migrated (its records now go through `csv_row_of()`).
- **Tests.** `tests/accept/csv_rows.cap` (every intended form, each type through a helper, a
  generic, a struct, a list, a map, an optional, an enum, a `Result`, an interface and a closure),
  one `tests/reject/csv_*.cap` per refused route, and `tests/unit/csv_agree.py`, which holds the
  C backend, stage 0 and the native backend to one model byte for byte and reads the result back
  with a strict RFC 4180 reader.
