# Sink types, decision S2: file contents

**Status:** decisions S2-1 to S2-9 (section 10) accepted as recommended by David, 9 December 2026.
Implemented so far, on the sink-type integration: `Bytes` and `ByteBuffer` as data that no write
accepts (section 3.1), `CSource` built from token constructors (section 4.1, then CSOURCE-V0.2.md,
whose option A makes it the compiler's privilege), and no format-agnostic write of computed text.
Declared formats (`FileFormat<T>`, section 3.2) are not built yet: binary output is `FileBytes`,
made only by privileged encoders (SINK-TYPES-PATHS-V0.1.md section 5.5). The text below is the
proposal as it was accepted.
**Parent:** [SINK-TYPES-V0.1.md](SINK-TYPES-V0.1.md), approved 9 December 2026. This document
changes none of it. It says how decision S2 can be built.
**Direction it answers:** David, 9 December 2026, offered a weaker split (raw writes take `Bytes`,
and any string converts to `Bytes`): "Keep S2 strict."
**Author:** Claude (review session, design sub-agent).
**Read against:** branch `lane/language/text-types` at `59e8f39a`. Every `file:line` below is in
that tree. No build or test was run for this document; sizes in sections 4 and 9 are estimates.

## 1. The problem

S2 says: file contents have no format-agnostic write; every write names a text type or is a
literal; binary data is `Bytes`, which carries its D1 label. An implementation stopped on five
facts.

1. `Bytes` does not exist. Binary output is built today as a `string`, one `char_str()` per byte
   (`compiler/native.cap:3783-3793`, `lib/shroud/png.cap:145-168`).
2. The proposal gives `CSource` one constructor, `escape_c`, which is for the inside of a string
   literal. Generated C is mostly names and numbers.
3. `compiler/main.cap:259` writes generated C and a native executable through one call.
4. No listed text type fits Capstan source (the formatter), assembly listings, the symbol map or
   numeric dumps.
5. S1 made `stdout_write` "the raw data channel" (`docs/SPEC.md:416`), and S2 does not say
   whether it, or `dir_create`, is in scope.

### 1.1 Inventory

The search, from the repository root:

```
grep -rn "write_file\|dir_write\|dir_create\|stdout_write\|write_csv_file\|write_log_file" --include=*.cap .
```

gives 156 lines. Counting calls needs the opening bracket and a word boundary:

```
P='(?<![A-Za-z0-9_])(write_file|dir_write|dir_create|stdout_write|write_csv_file|write_log_file)\('
grep -rnoP --include=*.cap "$P" . | wc -l                                         # 124
grep -rnP  --include=*.cap "^\s*//.*$P" . | grep -oP "$P" | wc -l                 # 13, in comments
grep -nP "$P" compiler/checker.cap | grep -vP '^\d+:\s*//' | grep -oP "$P" | wc -l  # 5, in diagnostics
```

124 − 13 − 5 = **106 calls**: `write_file` 60, `write_csv_file` 30, `dir_write` 6,
`stdout_write` 6, `dir_create` 3, `write_log_file` 1. (The rest of the 156 lines are the runtimes' definitions,
the back ends' dispatch tables and comments.) 69 calls are under `tests/`, 37 elsewhere.
`write_html_file` is outside the search: it has 37 calls, all in tests, and S2 does not change it.

These counts differ from the two figures in circulation (72 call sites of `write_file` and
`dir_write` data in the parent's table; 94 in the implementation note). I could not reproduce
either on this branch; the commands above are the basis for everything below.

"Origin" says where the bytes come from: **fixed** (written in the program), **program** (computed
by the program from its own data or from input it has checked and transformed), **input** (input
bytes kept as they arrived).

| # | Site | Calls | What is written | Origin | Type under this design |
|---|---|---|---|---|---|
| 1 | `verification/ccam_aggregate_native_*.cap` (21 of the 33 files; `…_stdout.cap` has two) | 22 | x86-64 machine code and images (`build/*.bin`), a `List<int>` turned into a string with `char_str()` | program | a declared format (3.2) owned by the candidate back end |
| 2 | `tools/native_driver.cap:238`, `tools/native_aggregate_driver.cap:226` | 2 | ELF executable from `image.bytes` | program | the same format |
| 3 | `tests/unit/native_assurance_vectors.cap:6`, `tests/unit/native_direct_elf_vectors.cap:40` | 2 | ELF images and their `.record` files | program | the same format |
| 4 | `lib/shroud/png.cap:168` | 1 | PNG | program | declared format `Png` |
| 5 | `tests/shroud/png_budget.cap:79`, `tests/io/input_and_files.cap:23` | 2 | all 256 byte values, to test the write itself | program | a format declared in the test |
| 6 | `compiler/main.cap:259` | 1 | generated C, or the native executable (`main.cap:436-444`) | program | two writes: `CSource`, and declared format `ElfImage` |
| 7 | `compiler/native.cap:4020` | 1 | symbol map: hex address, space, name | program | `TokenText` (4.4) |
| 8 | `verification/ccam_native_x64.cap:550,590,650`, `tools/native_driver.cap:250` | 4 | assembly listing | program | `TokenText` |
| 9 | `tests/shroud/vectors.cap:123` | 1 | pixel values in decimal | program | `TokenText` |
| 10 | `tests/native/maps.cap:41`, `tests/accept/no_false_positives.cap:57` | 2 | a literal joined to a number; a literal returned by a function | fixed | `TokenText` |
| 11 | `tools/fmt.cap:666` | 1 | the user's Capstan source, re-spaced | input, verified | declared format `FormattedSource` (4.3) |
| 12 | `examples/anchor/main.cap:77`, `examples/shroud/console.cap:112`, `examples/shroud/gallery.cap:116` | 3 | accessibility tree as JSON (`lib/shroud/a11y.cap:215`) | program; input through `escape_json` | `JsonText` |
| 13 | `tools/lsp.cap:664`; `tests/accept/json_text.cap:34,35,36` | 4 | JSON to standard output | program; input through `escape_json` | `JsonText` |
| 14 | `tests/fs/fs_ops.cap` (9); `tests/io/input_and_files.cap:29,39`; `tests/native/maps.cap:43` (2); `tests/accept/routes_public_grant.cap:18`; `tests/reject/unchecked_write.cap:4`, `route_public_handler_policy.cap:8`, `route_public_handler_writes.cap:10`, `route_public_handler_open_grant.cap:8`, `stdout_issuer_outside_main.cap:8` | 19 | a string literal | fixed | fixed text; no change |
| 15 | `tests/reject/route_loader_authorize_effect.cap:10`, `route_policy_effect.cap:8`, `route_loader_writes_indirectly.cap:9` | 3 | a `string` parameter; the test is about the route rule | program | the data becomes a literal, so the test still fails only for its own reason |
| 16 | `tests/reject/file_write_tainted.cap:3`, `stdout_write_tainted.cap:8`, `html_to_generic_file.cap:4`, `html_event_attribute.cap:6`, `html_unquoted_attribute.cap:6`, `html_url_attribute.cap:6`, `html_script_block.cap:6` | 7 | `Tainted`, or `Html` given to `write_file` | the thing the test refuses | still refused |
| 17 | `write_csv_file` (30: `tools/inventory.cap:281`, 2 accept tests, 27 reject tests), `write_log_file` (`tests/accept/contextual_output_sinks.cap:6`) | 31 | CSV, log text | typed already | unchanged |

Totals by type: declared binary format 29 (rows 1 to 5), plus row 6, which becomes one `CSource`
write and one binary write; `TokenText` 8; `JsonText` 7; a declared text format 1; fixed text 22
(rows 14 and 15); refused 7; already typed 31. 29 + 1 + 8 + 7 + 1 + 22 + 7 + 31 = 106.

Outside tests there are 37 calls. 36 need work: rows 1 (22), 2 (2), 4, 6, 7, 8 (4), 11, 12 (3)
and the language server in row 13. `tools/inventory.cap:281` needs none.

## 2. The design in brief

- **What a write accepts.** A file's content, or standard output's, is one of three things: a
  compiler-known **text type**, **fixed text**, or a value of a **declared format**. Not `string`,
  not `Tainted`, and not `Bytes`.
- **`Bytes` is data, not a sink type.** It is the packed byte sequence the language lacks. Anyone
  may build one, as anyone may build a `string`, and like a laundered `string` it has nowhere to
  go by itself.
- **A declared format** is an opaque struct whose defining file says how it becomes bytes. Only
  that file can build a value (CAP-PRIVATE), so its exported functions are the format's
  constructors: the PNG encoder, the ELF builder, the formatter's whitespace check. The compiler
  lists every declared format in the audit.
- **Generated source** is a text type whose constructors are tokens: fixed text, numbers, a
  checked identifier and an escaped string body. For C that set covers the code generator, with
  the exceptions named in 4.1.

So there is no format-agnostic write and no conversion from `string` that reaches a file. What
remains possible, and is said plainly in section 8, is a declared format whose constructor copies
its argument: a raw write with a name, in one file, on the audit's list.

## 3. `Bytes`, and binary output

### 3.1 The type

Two compiler-known types. Both hold bytes 0 to 255, packed one byte each.

| | `Bytes` | `ByteBuffer` |
|---|---|---|
| Mutable | no | yes, growable |
| Made by | `bytes("…")` with a `const string` parameter; `bytes_of_list(List<int>)` → `Bytes?` (none if any element is outside 0..255); `bytes_of_text(t)` for any text (`string`, `Tainted`, a text type); `buffer.freeze()` | `byte_buffer(capacity)` |
| Operations | `len()`, `at(i)` → `int`, `slice(a, b)`, `==` | `len()`, `at(i)`, `set(i, v)`, `push(v)`, `append(Bytes)`; `push` and `set` stop with CWE-704 outside 0..255, as `char_str()` does |
| `freeze()` | | gives a `Bytes` that takes over the storage and leaves the buffer empty: no copy, and no second owner of the bytes |

No new literal syntax is proposed: byte values that a string literal's escapes cannot express
(`compiler/lexer.cap:183`; I did not check which they are) come from `bytes_of_list`.

`bytes_of_text` may take a plain `string`. Restricting it to text types would protect nothing,
because the same bytes can be pushed into a `ByteBuffer` one at a time, which is the lesson of
#991 again; and it would stop honest uses (hashing a name, encoding a field inside a binary
format). It is safe because no write accepts `Bytes`. There is no "UTF-8 encoding" step to
restrict either: a Capstan `string` is already a byte string (`docs/SPEC.md:23`). A text type
needs no conversion to be written: the write takes it directly.

**Why two types.** A constructor that checks bytes and then wraps them (a format's validator)
needs to know they cannot change afterwards, so the thing a format holds is immutable. An encoder
needs to append. `freeze()` joins the two without the copy that `png.cap:6-10` and
REMEDIATION-REGISTER R8-SHROUD-005 complain of.

### 3.2 Declared formats: how binary is written

`std/fs` (or the compiler, until `std/fs` lands) declares one interface:

```java
interface FileFormat<T> { Bytes file_bytes(T self); }
```

A module declares a format with features the language already has (`opaque struct`,
`docs/SPEC.md:68-72`; interfaces, `docs/SPEC.md:218-248`):

```java
export opaque struct Png { Bytes data; }
impl FileFormat<Png> for Png { Bytes file_bytes(Png self) { return self.data; } }
export Png? png_encode(Pixmap pm) { ... }      // the constructor
```

The compiler adds three rules.

1. `impl FileFormat<X> for X` is accepted only when `X` is an `opaque struct` declared in the same
   file. So only that file builds an `X`, and no impl can be added for `Bytes`, `string` or
   someone else's type.
2. Each such impl is an AUDIT entry in every build: the type, the file, and the exported
   functions of that file that return it. This is the list the parent's limit 1 promises ("the
   guarantee is conditional on each one, by name").
3. A write's content may be an `X` with such an impl. A `Secret` field is refused in a format, as
   a `Secret` is refused by a write today (`compiler/checker.cap:2835-2836`).

Who may declare a format is decision S2-3.

The formats this repository needs: `Png` (`lib/shroud/png.cap`, built from a `Pixmap`);
`ElfImage` (`compiler/native.cap`, built only by `native_generate` from a checked program:
`elf_image` at `native.cap:3783` is already private to the file); the candidate back end's image
(`AGImage.bytes` and `CCAMDirectResult.bytes`, public `List<int>` fields today, written by rows 1
to 3); and `FormattedSource` (4.3).

**Why `Bytes` is not the sink type itself.** Every encoder here builds a `List<int>` and converts
it (`png.cap:166`, `native.cap:3784-3791`, row 1). If `Bytes` were writable, the conversion from
`List<int>` would be the universal constructor David refused. To restrict `Bytes` to "what an
encoder built" the compiler would have to know which module is an encoder, and that is what the
opaque wrapper says.

### 3.3 "Carries its D1 label", concretely

D1 is the rule that every value from outside the program carries an input label
(`docs/architecture/PROTECTED-BY-DEFAULT.md:94`; `docs/SPEC.md:567-578`). On 8 December David
decided that bytes from untrusted input carry that label and that there is no separate
`TaintedBytes` type (`docs/proposals/STDLIB-V06-PLAN.md:19-20`). The label today is a fact of a
whole-program analysis, not something a value holds at run time, and the analysis runs only for
programs with a public type or route (`docs/SPEC.md:573-578`).

What this design takes the sentence to mean:

- **No run-time tag and no second type.** A `Bytes` built from labelled values is labelled, by
  the rule that combining values takes the union. Where the analysis runs, L1 and L2 apply to
  `Bytes` as to anything else: a public struct cannot hold labelled bytes and a public handler
  cannot return them. Each new builtin in 3.1 must be classified for the R2 allow-list
  (`docs/SPEC.md:549-551`).
- **Input still arrives as `Tainted`.** `Tainted` is already "an immutable byte string from an
  untrusted source" with every byte kept (`docs/SPEC.md:24`, `read_bytes` at `:390`). So the
  type distinguishes who *built* a value: `Tainted` came from outside, `Bytes` was made by the
  program. It does not say where the information came from, because a program can read
  `t.at(i)` and push it.
- **The label does not govern writes.** A rule "labelled bytes are not written" would refuse the
  compiler, whose whole output derives from its input, which is what #991 found for strings (128
  errors). What stops unvalidated input reaching a file is the type of the content: `Tainted` is
  not accepted, and a format is built only by its constructors.

This is a reading, and S2's wording could be read as promising more. Decision S2-2.

### 3.4 Representation

| | `Bytes` | `ByteBuffer` |
|---|---|---|
| C runtime | a `CapStr` (`runtime/capstan_rt.h:186`: length, then bytes), allocated pointer-free as `cap_escape_c` does (`:1264`) | length, capacity and storage, the shape of the runtime's own `CapBuf` (`:945`) |
| Native runtime | the string object (length, bytes, padding; `compiler/native.cap:270`), allocated with the `NK_ATOMIC` descriptor, "no references" (`native.cap:565-569`, `:781`) | a three-word header and one atomic block |
| Stage 0 | Python `bytes` | Python `bytearray` |

A performance review found that a native `List<int>` costs eight bytes per byte. The C runtime's
does too (`CapVal`, `capstan_rt.h:318-322`). The compiler's own code buffer is such a list
(`NGen.code` and `NGen.data`, `native.cap:144-145`; 44 and 18 uses). `ByteBuffer` is the packed
byte list that review asked for; moving the back end onto it is separate work (stage 9 in
section 9) and is not needed for S2.

**Collector.** Both types are leaves: the collector never scans their bytes. No new object kind
is needed in either runtime. I did not read how the native collector treats a block that is
handed from one header to another, which is what `freeze()` does; that needs checking when it is
built.

**`Secret`.** There is no conversion from `Secret` to either type, and a `Secret` cannot be put
in a format. A growing `ByteBuffer` leaves its old storage behind as garbage with the bytes still
in it, so it is not a container for key material unless its capacity is reserved first. Seachest
keeps its own zeroising services; I did not read them, and this design does not change them.

## 4. Generated source code

### 4.1 `CSource`

**Constructors.**

| Constructor | Gives |
|---|---|
| fixed text (a literal, a `const`, a constant parameter, `int_to_str()`, an interpolated `int` or `bool`, joins of those) | itself; the rule every text type has (`compiler/checker.cap:2066-2079`) |
| `c_ident(string)` → `CSource?` | the argument, if it is a C identifier (`[A-Za-z_][A-Za-z0-9_]*`), is not a C keyword, and is within a length bound; otherwise none. It returns the same bytes, so it need not allocate |
| `escape_c(text)` → `CSource` | the inside of a string literal, as today (`runtime/capstan_rt.h:1262-1277`) |
| `+`, `+=`, `join(List<CSource>, fixed text)` | `CSource` |

That is the whole set. It guarantees where each byte came from, not that the result is C; see
section 8.

**Two things the language needs first**, both small and both general to text types:

- `join()` accepts only `List<string>` and `List<Tainted>` today (`checker.cap:2857-2871`). It
  must accept a list of a text type with a fixed-text separator. The code generator calls
  `join` 13 times and depends on it for its single allocation of the output.
- A text type has no `len()` and no `==` (`checker.cap:1977-1978`, `:1839`). `len()` is needed
  (`tools/lsp.cap:664` measures the body it sends). `==` can be avoided.

**Is the set enough for `compiler/codegen.cap`?** I went through every helper. The file is 1,050
lines with 22 functions that return C text.

| Piece of C text | Where | Constructor |
|---|---|---|
| Keywords, punctuation, runtime names (`cap_add`, `CapList*`, `INT64_C(`) | everywhere | fixed text |
| Runtime function for a builtin | `builtin_c`, `:342-423`, 80 returns, each a literal | fixed text; the return type changes, the body does not |
| Suffixes and choices held in a local (`"_proved"`, `"else if"`, `" == NULL"`) | `nf` `:160`, `u` `:169`, `fname` `:269-277`, `af` `:300`, `cf` `:540`, `su` `:567`, `iu` `:596`, `kw` `:760`, `cmp` `:789` | fixed text, once the local is declared `CSource` |
| Numbers: literals, tags, slots, source locations | `:145`, `loc` `:35-37`, `:194`, `:229`, `:762`; 26 `int_to_str` calls in all | fixed text (`int_to_str`) |
| Temporaries | `fresh` `:30-33`: `"_t" + int_to_str(n)` | fixed text |
| C type of a Capstan type | `ctype` `:48-68` | fixed text, and `c_ident` for `"S_" + t.name`, `"E_" + t.name` (`:53-54`) |
| Program names behind a fixed prefix: `u_`, `g_`, `f_`, `S_`, `E_`, `v_`, `fn_`, `pol_`, `CapPolArgs_`, `cap_recheck_` | about 60 places on about 45 lines, for example `:154-155`, `:165`, `:178`, `:185`, `:198`, `:229-240`, `:444`, `:456`, `:521`, `:587`, `:686`, `:766`, `:802-812`, `:837-838`, `:854-883`, `:930-991` | `c_ident`, on the prefixed name |
| File names in `#line` and in the file table | `:661`, `:925` | `escape_c`, as now |
| Statements, expressions, declarations assembled from the above | 643 `+` operators on 165 lines; `Seq`, `hoist`, `wrap`, `call_list`, `operands` | joins; unchanged text |

Pieces that fit none of the constructors as the code stands:

1. **String literal bodies** (`:147`, and test names at `:1031`). The lexer escapes them with
   `escape_c` and stores the result in `Token.s`, a `string` (`compiler/lexer.cap:220`, `:259`,
   `:326`; `compiler/ast.cap:119`). Once `escape_c` returns `CSource` that field cannot hold it,
   and the checker and the native back end read the same field as a string
   (`checker.cap:2593`, `:2967`; `native.cap:2527`). Two ways out, decision S2-7: the code
   generator decodes the body with `lit_bytes` (`native.cap:2022`) and escapes it again, which
   needs nothing new and gives the same bytes because `escape_c` has one output per input; or
   tokens and nodes carry a `CSource` field from the lexer.
2. **Operators** (`:249`, `:261-268`): `op` is the token's text, a `string`. A private function
   in the file maps the eleven operators to literals. No new constructor.
3. **`"cap_" + f`** (`:483`), where `f` is `"sql_query"` or `"run"`: written as two literals.
4. **Comparisons of C text with `""` or a literal** (`:118`, `:125`, `:571`): a `len()` test or a
   `bool`.
5. **Names that are not identifiers.** The checker makes `"dispatch$" + iface + "$" + meth`
   (`checker.cap:4490`). I could not establish whether such a name ever reaches the code
   generator. If one does, `c_ident` refuses it and the compiler stops with an internal error,
   which is better than relying on a compiler extension.
6. **Long names.** `validate_ident` stops at 255 bytes (`capstan_rt.h:1209`); mangled generic
   names (`checker.cap:3983-3987`, `:4216-4217`) are joins of several names and can be longer.
   `c_ident` needs its own bound, to be chosen from the longest name the test suite produces.

`c_ident` gives an optional, and 60 unwraps would bury the generator. One private helper,
`CSource cid(string name)`, returns the identifier or reports an internal compiler error and
returns a fixed placeholder that does not compile.

**Size of the change, honestly.**

| | Count |
|---|---|
| Functions that return C text as a `string` | 22 of 36; four more return it in a `Seq` or a list (`hoist`, `operands`, `generate_lines`, `generate_pass`) |
| Parameters that carry C text (`emit`, `coerce`, `to_val`, `from_val`, `hoist`, `wrap`, `call_list`, `unwrap_opt`, `grant_value_equal`) | 11 |
| Struct fields (`Gen.out`, `Seq.pre`, `Seq.names`; `Emitted.parts` in `main.cap:267`) | 4 |
| Local declarations that become `CSource` or `List<CSource>` | 73 of 79 |
| Places a name, operator or literal body enters | about 67, on 53 lines |
| `+` operators that need rewriting | 0 of 643 |

About 170 changed lines in `codegen.cap` and about 20 in `main.cap`, none in the lexer under the
first option of S2-7. The implementation note counted 309 joins; I count 643 `+` operators on 165
lines (`grep -o ' + ' compiler/codegen.cap | wc -l` gives 645, two of them integer additions).
Whichever count is right, the joins are not the work: a text type joined to fixed text or to
itself keeps its type (`docs/SPEC.md:365`), so they compile as they stand once the types around
them change.

**Cost at run time.** `c_ident` scans each name where it is used, and code generation runs up to
13 times per compilation (`MAX_ROUNDS = 12`, `compiler/ranges.cap:522`; `codegen.cap:897-914`).
Checking a prefixed name means joining the prefix first, one more allocation per use. I did not
measure this. The gate is the self-compilation's time and its 64 MiB heap (`codegen.cap:894-896`).
If it costs too much, `c_ident_after(const string prefix, string rest)` does the same check in
one allocation.

**Migration that keeps the compiler building.** The compiler is built by stage 0, an untyped
Python translator (`bootstrap/capstan0.py`), then by itself, and the C from the second and third
stages must be identical (`Makefile:16-32`). Stage 0 always compiles the current source, so a new
type needs only to be *named* there; the work-in-progress `Arg` type cost stage 0 five lines
(branch `lane/language/run-args`, `9b0a2368`: 172 lines added and 33 removed in five files).

A text type never converts to `string`, and the expression generator is one knot of mutually
recursive functions (`gen_expr`, `gen_binary`, `gen_method`, `gen_call`, `gen_authorize`,
`operands`, `hoist`, `wrap`, `coerce`), so the generator cannot be typed one function at a time
without a temporary conversion in one direction or the other. The order proposed:

1. Language first, used by nothing: `CSource`, `c_ident`, `join` and `len()` for text types, in
   the checker, both back ends, both runtimes, stage 0 and SPEC. `escape_c` keeps returning
   `string` for now, and a second name returns `CSource`.
2. The generator in one pull request: the types, `cid`, the operator table, the literal bodies.
   Its test is that **no byte of generated C changes**: the C for the compiler itself and for
   every program in `tests/` is the same before and after, which the fixpoint check and the
   expected outputs already compare.
3. `main.cap` writes `CSource` (5.1). The write still accepts `string` until stage 8 of section 9.
4. `escape_c` returns `CSource` only; the second name goes.

Step 2 is large for one pull request (about 190 lines) but it is one mechanical change with an
exact oracle, and splitting it would mean adding a `string`-to-`CSource` bridge to the compiler's
own source, which is the thing S2 forbids.

### 4.2 Why not a tree of C syntax

The prior art builds safe values in two ways. Kern's safe types and the Trusted Types API give
*string-like* values with a short list of constructors: a compile-time constant, an escaper, a
join, a template. Wang, Bangert and Kern describe the same at scale, with conversions from
plain strings confined to reviewed, listed code. None of them requires a syntax tree of the
output language. A tree (a C abstract syntax and a printer) would give well-formed C by
construction, which tokens do not, at the price of rewriting all 643 joins as constructor calls.
The injection property, that nothing from a source file reaches C except as a checked name, a
number or an escaped literal, does not need it. So: tokens now; a tree is a separate project if
well-formedness is ever wanted.

Trusted Types has one more idea this design uses: a page lists by name the policies that may
create trusted values, and the browser refuses any other. Rule 2 of 3.2, with decision S2-3, is
that list.

### 4.3 Capstan source: the formatter

The guarantee wanted is the one SPEC states (`docs/SPEC.md:660-662`): only whitespace changed.
`tools/fmt.cap` already checks it before it writes: it scans its own output and requires the same
tokens with the same text (`fmt.cap:655-661`, `same_tokens` at `:352-358`), then calls `trust()`
with that reason as a comment (`:666`).

The check can be the constructor. `tools/fmt.cap` declares a format:

```java
opaque struct FormattedSource { Tainted text; }
FormattedSource? formatted(Tainted original, Tainted candidate) { ... scan both, same_tokens ... }
```

and writes a `FormattedSource`. The justification that is a string literal today becomes the
only code that can build the value. Two consequences. The format holds input bytes, on purpose:
it is a validator in the parent's sense (a constructor that takes `Tainted`), decision S2-4.
And it is not a text type: nothing is joined, the whole file is checked at once.

A program that *generates* Capstan source (none exists in the repository) would want a text type
like `CSource`, with the lexer's own escaping for string bodies. It should not be built until
something needs it.

### 4.4 Assembly listings, symbol maps, numeric dumps: `TokenText`

These need no encoder at all.

- The assembly listing (`verification/ccam_native_x64.cap`) is literals and 17 `int_to_str`
  calls; its labels are `"cap_fn_" + int_to_str(i)` and the like (`:19-24`, `:44-49`, `:71-72`).
- The numeric dump (`tests/shroud/vectors.cap:121-123`) is numbers joined by spaces.
- The symbol map (`compiler/native.cap:3821-3834`) is a hex address, a space and a function or
  runtime-routine name.

One type serves all three, and would serve a linker script or a dependency file: **`TokenText`**,
whose constructors are fixed text, numbers (decimal by `int_to_str`; hex by a new
`int_to_hex(value, digits)`, since `nx_hex` at `native.cap:3836-3845` slices a digit string and
so yields computed text), and `token_word(string)` → `TokenText?`, the identifier check without
C's keyword list. It is also the type of a write whose content is fixed text built up over
several statements (rows 9 and 10 of the inventory).

**Where one general type is better, and where it is not.** A general "text made of tokens" type
is right when the output holds only the program's own text, numbers and names: no language needs
its own type for those, and a type per listing format (`AsmText`, `MapText`, `DumpText`) would
add compiler-known types that differ in nothing. A type per language is needed exactly when
arbitrary run-time text must be embedded, because the escaping is the language's own: a C string
body, a JSON string, HTML text. That is why `CSource`, `JsonText`, `Html` and `CsvText` are
separate and never convert to each other. `CSource` is then `TokenText` plus `escape_c` and C's
keyword list; whether the compiler should know that relation is not needed for anything here, and
I recommend it does not.

I could not establish that every key of `g.fn_lab` and `g.rt_lab` passes `token_word`
(`native.cap:3823-3829`). A name that does not is left out of the map with a diagnostic.

To keep new text types cheap, they should be one type kind with a name and a table row (encoder
names, and whether the compiler applies the encoder itself), as host handles are one kind with a
name (`mk_named(TY_HOST, "Directory")`, `checker.cap:2556`), rather than one `TY_` constant each
as `Html`, `LogText` and `CsvText` are (`compiler/ast.cap:45-47`).

## 5. One write per output kind

### 5.1 `compiler/main.cap`

`compile()` fills `Emitted.parts`, a `List<string>`, with either the C lines or the one native
image (`main.cap:436-444`), and `main` joins and writes it (`:253-259`). Under this design
`Emitted` is an enum of two cases, C lines (`List<CSource>`) and a native image (`ElfImage`), and
`main` matches on it and makes one of two writes. The comment at `:250-251` still holds: the join
happens after the syntax tree is unreachable. `native_generate` returns `ElfImage?` instead of
`string?` (`native.cap:3913`), and `elf_image` fills a `ByteBuffer` instead of pushing one-byte
strings (`:3783-3793`).

### 5.2 The write builtins

| Builtin | Status under this design |
|---|---|
| `dir_write(d, rel, data)`, `dir_create(d, rel, data)` | In scope: both put content in a file, and the checker already gives them one rule (`checker.cap:2553-2560`). `data` is a text type, fixed text or a declared format. `dir_create` differs only in refusing an existing name |
| `dir_make`, `dir_remove` | No content. Their paths belong to #981 |
| `stdout_write(out, data)` | In scope; see 5.3 |
| `write_file(path, data)` | `data` as for `dir_write`, except that it keeps refusing `Html`, `CsvText` and `LogText`, which have their own builtins (`checker.cap:2831-2832`), so the tests of that rule stay as they are. Removed with its path by #981 |
| `write_html_file`, `write_csv_file`, `write_log_file` | Content already typed (`checker.cap:2822-2828`). Unchanged by S2; removed by #981 for their `string` paths |

Whether a write names its type in its own name (`write_csv_file`) or takes it from its argument's
type (`dir_write(d, p, csv)`) is decision S2-5. Either satisfies "no format-agnostic write",
because the thing S2 removes is a write that accepts `string`. One rule in the checker serves
`dir_write`, `dir_create` and `stdout_write`.

### 5.3 `stdout_write` and S1

S1 says raw bytes to standard output need a capability from `main`. SPEC implements that as "the
data channel … `data` is trusted `string` only, as for `write_file`" (`docs/SPEC.md:416`). The
checker's own comment sees the gap: "Until file contents are typed, `write_file()` on a device
path still can" (`checker.cap:2702-2704`).

The two decisions answer different questions and both stand. The `StandardOutput` handle says
**who** may write to the stream: only code `main` gave it to. S2 says **what** may be written. A
pipe is read by another program exactly as a file is, so a computed `string` is no safer there.
Under this design `stdout_write` accepts what `dir_write` accepts: a text type, fixed text or a
declared format, and not `string`, `Tainted` or `Bytes`. "Raw" in S1 then means "not encoded for a
terminal", which is what distinguishes it from `print()`, and not "of any type". This narrows what
`#999` built, and needs SPEC's row amended. Its cost is small: of the six calls, four write JSON
built from literals and `escape_json` (row 13), one writes a literal and one is a reject test.

The language server's frame, `"Content-Length: " + int_to_str(n) + "\r\n\r\n" + body`
(`tools/lsp.cap:664`), is fixed text and a number joined to `JsonText`, so it is `JsonText` by
the join rule although the header is not JSON. The type records where the bytes came from, not
that the whole is one JSON document.

## 6. `trust()` and `check_laundering` after S2

S2 removes three of the places a `string` computed at run time can still go: the data of
`write_file`, of `dir_write` and `dir_create`, and of `stdout_write`. It also removes the one use
of `trust()` that reaches a sink outside tests (`tools/fmt.cap:666`).

The binary sites stop using `char_str()` altogether. Today every one of them rebuilds a string
from numbers, which is the pattern `check_laundering` exists to police
(`checker.cap:8222-8232`).

What still accepts a run-time `string` after S2, from the parent's inventory, and so what remains
before the two can be deleted (parent step 7):

| Sink | Parent step |
|---|---|
| Paths: `read_file`, `write_*_file`, `workspace_*`, the `dir_*` relative path | 3 (#981) |
| `run()` arguments | S3 (branch `lane/language/run-args`, in progress) |
| `host_directory` root, `host_tcp` and `host_udp` address | 6 (S4) |

Other uses of `trust()` in the repository give a `string` that goes to no sink S2 covers:
`lib/hol/e2e_model.cap:27` (text handed to the HOL term parser) and four tests
(`tests/shroud/fd_probe.cap:10`, `tests/accept/untrusted.cap:13`,
`tests/accept/fast_hash_integrity_trust.cap:5`, `tests/native/crypto.cap:12`). They need the
parser or the test to take `Tainted`, or to copy; none is S2 work.

One thing S2 settles for the compiler itself. `compiler/lexer.cap:3-5` says nothing from a source
file reaches the generated C except through `validate_ident`, `validate_int` and `escape_c`.
Today that sentence depends on the laundering analysis, since the text passes through `string`
fields for the whole compilation. With `CSource` it is checked where the C is assembled.

## 7. Alternatives considered

| Alternative | Why not |
|---|---|
| **The weaker split:** raw writes take `Bytes`; any string converts | Refused by David, 9 December. Every laundered string reaches a file in one call, so S2 would constrain nothing |
| **An audited issuer for raw writes**, `main` or a test only, like `host_stdout()` | It is the weaker split with a count. The handle can be passed anywhere, and one audit line then covers every byte of every kind written through it. A declared format gives an audit line per format, a type at every write and a fixed set of functions that can build the value. Where a raw write is really wanted, a declared format whose constructor copies says so more precisely than a handle does |
| **`Bytes` as the sink type**, built only by encoders | The compiler cannot tell an encoder's `List<int>` from anyone's (3.2). The restriction has to live in a module boundary, which is the opaque wrapper |
| **A sink rule on the D1 label** ("labelled bytes are not written") | Refuses every program that transforms input, the compiler first (3.3). It is the analysis the parent proposal deleted, under another name |
| **A syntax tree for C** | 4.2: not needed for the property, and a rewrite |
| **A checker for whole output** (`c_checked(string)` → `CSource?` that parses the finished C) | A parser can say the text is C. It cannot say the C is what the compiler meant rather than what a source file injected, which is the question |
| **Typing the lexer's tokens** (`Token.s` as an identifier type) | `Node.s` is read as a `string` throughout an 8,609-line checker. Checking names again where the C is built costs a scan and touches one file |
| **A text type per listing format** | 4.4: types that differ in nothing |
| **Leaving `stdout_write` as it is**, on the ground that the handle is a capability | 5.3: the capability answers who, not what |
| **A raw write for tests only** | Tests would exercise a sink no program has. Row 5 declares a format in the test instead |

## 8. Limits

1. **An encoder can be wrong.** A PNG encoder can write a bad image, the ELF builder a bad
   header. The design says only that the bytes came from that encoder.
2. **A declared format can be a copy.** A module may declare a format whose constructor takes
   `Bytes` and returns it wrapped. That is a raw write. The compiler cannot tell an encoder from a
   copy. What the design gives is that the language and its library contain no such thing, that
   each one is a declaration in one file with a name, and that the audit lists it with its
   constructors. How much further to go is decision S2-3.
3. **`CSource` is not C.** It guarantees that every byte is fixed text the programmer wrote, a
   number, a checked identifier or an escaped literal body. It does not guarantee that the pieces
   form a C program, that brackets balance, or that the program means what was intended. A wrong
   code generator still generates wrong code.
4. **Fixed text is trusted as written.** A programmer who writes `"system("` in a literal has
   written it.
5. **A checked name can still be the wrong name.** `c_ident` keeps a name inside one token. It
   does not stop a program's name meeting a runtime's; the fixed prefixes do that, as now.
   `token_word` does not know the target's reserved words.
6. **Information still flows.** A program can read input a byte at a time and build `Bytes`, or
   choose between literals by what it read. The types record who built a value.
7. **The label does not stop a write.** D1 governs public structs and public handlers, where its
   analysis runs. It does not govern files.
8. **Content and name are not tied.** Nothing stops a `Png` being written to a path ending in
   `.sh`. Paths are #981.
9. **The reader decides.** A file or a pipe is interpreted by whatever opens it. The type names
   what the program built, not how it will be read.
10. **The formatter's guarantee is its scanner's.** `formatted()` proves the tokens are equal as
    `tools/fmt.cap` defines tokens. An error in `scan` is an error in the constructor.
11. **Stage 0 checks no types.** The compiler built by stage 0 obeys these rules only once it
    has checked its own source, which the build does next (`tests/run.sh:1809`).
12. **Keeping input as it arrived is expressible only through a declared format** (S2-4), and
    not at all if S2-3 confines formats to the standard library.

## 9. Order of work

Each stage is one pull request that leaves the tree building. Until stage 8 the writes accept the
new content types *as well as* `string`, so sites move one at a time; stage 8 removes `string`.
Sizes are estimates from reading, not from building; the only measured comparison is the `Arg`
type above.

| # | Stage | Files | Tests | Size | After |
|---|---|---|---|---|---|
| 1 | Text types: `join` and `len()`; named text kinds from a table; `TokenText`, `int_to_hex`, `token_word`; `JsonText` from `escape_json` | `compiler/ast.cap`, `checker.cap`, `codegen.cap`, `native.cap`, `bootstrap/capstan0.py`, both runtimes, SPEC | accept and reject tests per constructor and per join position, as `tests/reject/text_csv_*` | 400 to 600 lines | nothing |
| 2 | `CSource`, `c_ident` | same | constructor tests; names with `$`, keywords, the length bound | 150 to 250 | 1 |
| 3 | `Bytes`, `ByteBuffer` | same, and `lib/native/rt.cap` | range checks, `freeze`, collector stress (`CAPSTAN_GC_STRESS`), `Secret` refused, C and native agree | 600 to 900 | nothing |
| 4 | `FileFormat`, the three rules of 3.2, the AUDIT entry; writes accept text types and formats, still also `string` | `checker.cap`, both back ends, stage 0, SPEC | impl refused for a non-opaque or foreign type; the audit lists formats; a format written and read back | 300 to 500 | 3 |
| 5 | The code generator (4.1, step 2) | `compiler/codegen.cap` | generated C byte-identical | about 190 changed lines | 2 |
| 6 | `main.cap` splits its output; `ElfImage`; symbol map as `TokenText` | `compiler/main.cap`, `native.cap` | both fixpoints (`Makefile:32`, `:48`) | about 80 | 4, 5 |
| 7a | PNG and the accessibility JSON | `lib/shroud/png.cap`, `a11y.cap`, 3 examples, 2 tests | Shroud's golden images and JSON unchanged | about 120 | 1, 4 |
| 7b | The candidate back end's image type; drivers; assembly listings | `verification/ccam_*` (22 files with writes), `tools/native_driver.cap`, `native_aggregate_driver.cap`, 2 unit tests | the `.bin` and `.s` outputs unchanged | about 250, mostly the same six-line edit | 1, 4 |
| 7c | Formatter and language server | `tools/fmt.cap`, `tools/lsp.cap` (12 functions take the output list) | formatter and LSP suites; `fmt` has no `trust()` | about 100 | 1, 4 |
| 7d | Remaining tests (rows 5, 9, 10, 15) | `tests/` | each test's own | about 60 | 1, 4 |
| 8 | The writes refuse `string`; `escape_c` returns `CSource` only; SPEC rows for `write_file`, `dir_write`, `stdout_write` | `checker.cap`, SPEC, reject tests | new reject tests: a computed `string`, `Bytes`, and each #991 reproducer at each write | about 150 | 5, 6, 7a to 7d |
| 9 | Optional: the native back end's `code` and `data` become `ByteBuffer` | `compiler/native.cap` | native fixpoint; heap and time before and after | 62 uses | 3 |

In parallel: 1 and 3; then 2 and 4; then 5 beside 7a to 7d; 9 any time after 3. Stages 1 to 4 and
8 are the language lane's. 5, 6 and 7b touch the compiler and the native path; 7a is Shroud's; 7c
is tools. SPEC changes for a stage travel with it, since each describes only its own change.

Stage 5 does not weaken a test: its oracle is that outputs are identical. Stage 8 changes the
expected message of reject tests in row 16 where the reason for refusal changes, and edits the
three tests of row 15; its description must say so.

## 10. Decisions for David

| | Question | Recommendation | What it costs |
|---|---|---|---|
| S2-1 | Is "strict" this: a write's content is a text type, fixed text or a declared format, and `Bytes` alone is never written? | Yes | One opaque struct and one impl per binary format. Four in this repository |
| S2-2 | Does "carries its D1 label" mean 3.3: no run-time tag, no second type, input stays `Tainted`, and the label governs public data but not writes? | Yes | The decision of 8 December, "untrusted bytes are not written", is then enforced as "nothing is written that a constructor did not build", not as a fact about where information came from. No rule of the second kind can be met by the compiler itself |
| S2-3 | Who may declare a format? (a) only the standard library and the compiler; (b) any module, each an AUDIT entry in every build; (c) as (b), and an error under `--release` outside the standard library | (b) now, as S4 already allows "a separately named issuer that the audit counts"; revisit (c) once `std` holds the formats applications need | (a) and (c): an application cannot write a binary format the library lacks, and this repository's own tools, tests and verification files need an exemption by path or flag, which the compiler cannot verify (the same test admits any directory named `lib/net/`, `checker.cap:2229-2235`, `:2658`). (b): limit 2 stands, counted |
| S2-4 | May a format's constructor take `Tainted`? The formatter needs it. | Yes, and the audit entry marks such formats, so they are counted apart | A constructor that copies input to a file is expressible, in a named and listed declaration. If no: `capstan fmt` cannot be written in Capstan |
| S2-5 | One write whose content type is its argument's type, or one named write per type? | The argument's type, for `dir_write`, `dir_create` and `stdout_write`; the named builtins stay until #981 removes them | The call does not show the type; the declaration of the value does. Named writes would mean a builtin per type and per destination (file, new file, standard output) |
| S2-6 | Does `stdout_write` accept only what a file write accepts (5.3)? | Yes | S1's "raw" is read as "not encoded for a terminal". SPEC's row changes. No call outside tests is affected |
| S2-7 | String literal bodies in generated C: decode and escape again in the code generator, or carry `CSource` from the lexer in tokens and nodes? | Decode and escape again; measure; move to the second only if the time shows | First: two scans per literal per pass. Second: a field on every node, against a 64 MiB heap, and a change to the lexer, parser and syntax tree |
| S2-8 | Add `TokenText` as a compiler-known text type (the parent lists five; this is a sixth), and build new text types from a table? | Yes to both | One more name in the language. Without it, listings and dumps need a type each, or a fixed-text-only write that cannot be built up across statements |
| S2-9 | Is the order in section 9 accepted: additive until stage 8, the generator in one pull request, the native code buffer left for later? | Yes | For the length of stages 4 to 7 a write accepts both `string` and the new types |

## 11. What I could not establish

- The counts 72 and 94 for write sites (1.1).
- Whether a name containing `$` reaches the code generator, and the longest mangled name (4.1).
- That every native label passes `token_word` (4.4).
- The run-time cost of `c_ident` and of re-escaping literals (4.1, S2-7); nothing was measured.
- How the native collector treats storage handed over by `freeze()`, and how Seachest's zeroising
  would meet `ByteBuffer` (3.4).
- Whether any test or tool is compiled with `--release` and writes a file through a format that
  option (c) of S2-3 would refuse; `tests/run.sh:1821` checks the examples with `--release`.
- All sizes in section 9.
