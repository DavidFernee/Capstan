# Capstan v0.1 language reference

The stable core of the language (the part that will not change before 1.0) is specified, with a checked grammar and examples, in [`spec/`](../spec/index.md); where that document and this reference differ, that document was verified against the implementation more recently.

## Lexical structure

- Comments: `// line` and `/* block */`.
- Bidirectional text controls (U+202A–U+202E, U+2066–U+2069, U+200E, U+200F, U+061C), zero-width
  characters (U+200B–U+200D, U+2060) and a byte-order mark (U+FEFF) are errors anywhere in a
  source file, comments and strings included (CWE-1007, Trojan Source). That includes a
  byte-order mark at the very start of a file: Capstan source is UTF-8 without one.
- Identifiers: `[A-Za-z_][A-Za-z0-9_]*`.
- Integer literals: decimal, must fit in a signed 64-bit integer (otherwise a compile error);
  or hexadecimal, `0x` followed by up to 16 significant hex digits, which use all 64 bits as in
  Java (`0xFFFFFFFFFFFFFFFF` is `-1`, `0x8000000000000000` is the smallest int).
- Character literals: `'a'`, `'\n'`, `'\''`; they are `int` values 0–255. One holds exactly one
  byte or one escape; a quote and a line feed must be written as escapes (`'''` and a literal
  broken across two lines are errors).
- String literals: `"..."` with escapes `\n \t \r \0 \\ \" \'`. Strings are byte sequences.
- Keywords: `struct const if else while for return break continue true false none new let protected policy public private opaque linear lockable locking lock_order route test authorize assert_denied assert_granted`.
- Lists in the syntax have no trailing comma and are not empty where they stand for "one or
  more": `f(1, 2,)`, `new P{x: 1,}`, `enum E { A, B, }`, `Pair<int, int,>` and `|int a,| a` are
  syntax errors, and so are empty type arguments (`P<>`, `g<>(x)`), an empty payload
  (`enum E { A() }`), empty bindings (`case A()`) and an enum with no variants (`enum E { }`).
  A variant without values is written `E.A`, not `E.A()`. The arrow of a function type and of
  a closure's result is the single symbol `->`, with no space in it. `new List<T>()` and
  `new Map<T>()` take no `?`. `new List<T>(n, v)` makes a list of `n` elements, each `v` (`n`
  evaluated first); a negative `n`, or one beyond the limit on one list, stops the program with
  CWE-789. `new Map<T>()` takes no arguments.

## Types

| Type | Meaning |
|---|---|
| `int` | signed 64-bit integer; all arithmetic is overflow-checked |
| `bool` | `true` / `false` |
| `string` | immutable, trusted byte string |
| `Tainted` | immutable byte string from an untrusted source |
| `Tainted int`, `Tainted bool` | a labelled scalar: an integer or Boolean computed from input ([IMPLICIT-FLOW-V0.1.md](proposals/IMPLICIT-FLOW-V0.1.md) R2, decision 9 of 13 December 2026). An `int` or `bool` converts to its labelled form; a labelled one never converts back (to a variable, field, parameter, return or element declared `int` or `bool`), and `List<Tainted int>` and `List<int>` do not convert either way. An operator with a labelled operand gives a labelled result; a comparison involving `Tainted` text is a `Tainted bool`, except a *decision*: a whole `Tainted` value compared with `==` or `!=` against fixed text (a literal, a `const`, a constant parameter, or a join of these), which is a `bool` (a piece that `text_part()` returns is a whole value too, and the rule on "Text that input chooses" below still follows the answer). Where the language wants any integer or Boolean (an operand, a condition, an index, a builtin's size or bound), a labelled one is accepted and the label stays on the result. Turning a labelled number into text, by `int_to_str`, interpolation or any other conversion, gives `Tainted` text (decision 11 of 13 December 2026, amending I4: the digits as a trusted `string`, compared with fixed text, were an unlabelled decision about the number); `print` and `println` still write a labelled number's digits as they stand, since they encode what they print and allow no comparison. `char_str` of one is `Tainted`. A slice of `Tainted` text compared with fixed text is a `Tainted bool`, not a decision: a slice is part of the value. **Generic code.** When a type argument of a generic function or of a method of a generic struct holds input at any depth (`Tainted`, a labelled scalar, `ByteInt`, `Bytes`, or a struct, enum, list or optional holding one), an `int`, `bool` or optional of one that the declaration returns is returned as the labelled form, because the body may have computed it from the elements: `has()` of a `Set<Tainted>` is a `Tainted bool`, `has()` of a `Set<int>` a `bool`. An `impl` method may return the labelled form of the `int` or `bool` its interface declares (`less` on `Tainted` returns a `Tainted bool`). A validator is what turns a labelled value into a plain one: `validate_int(int_to_str(n))` for a number. A plain value it gives still counts as chosen by input where text is repeated ("Text that input chooses" below) |
| `Secret` | a credential; cannot be printed, concatenated, compared with `==` or read |
| `Html` | text escaped for HTML (from `escape_html()`); a **text type** (see "Text types" below). Its fixed text is markup, which must be written where it is used, as a literal: a named constant or any other `string` is refused (CWE-116, CWE-79). Every `Html` value, a lone literal included, is complete markup (it ends in element text). Typed fragments (`Html<Flow>` and the rest) are built only by `html"..."` literals. Written to a file only by `dir_write_html()` |
| `LogText` | text escaped for logs and terminals (from `escape_log()`); a **text type** (see "Text types" below), and the one the compiler encodes for: a `string` that meets `LogText` (joined to it, returned, initialised, assigned, stored in a field, a list element, a map value or an enum value, wrapped in an optional, or passed where it is required, a closure's parameter and a type argument included) is converted by `escape_log()`, which the compiler applies to its computed parts; fixed text joins as written. Printable ASCII and valid UTF-8 text are kept; control bytes, invalid UTF-8, C1 controls, bidirectional controls, line and paragraph separators and the byte-order mark become `\xNN`. Every backslash is doubled, so the output has two escapes only (`\\` and `\xNN`): one encoded string reads back exactly, and encoded pieces joined together read back to the joined input, because no escape can form across a join of encoded pieces. Fixed text is the program's own and is not encoded, so a backslash the program writes itself is taken as written: a literal that ends in a backslash, followed by computed text, can read as an escape (`"C:\\temp\\" + name` with a name beginning `x1b` prints `C:\temp\x1b…`). No control byte is ever written; a program that needs its log to read back exactly ends its literals without a backslash or encodes the whole line with `escape_log()`. `+=` follows the same rule as `+`, and `escape_log()` of `LogText` is that text unchanged (encoding is applied once). Accepted by terminal output and `write_log_file()` |
| `CsvText` | CSV field/row text from `escape_csv()`; a **text type** (see "Text types" below): it joins only with `CsvText` and fixed text, and a computed `string` must pass through `escape_csv()` wherever it meets the type (CWE-116); formula-leading values are neutralised and the value is written to a file only by `dir_write_csv()` |
| `CSource` | C source text ([CSOURCE-V0.1.md](proposals/CSOURCE-V0.1.md), [CSOURCE-V0.2.md](proposals/CSOURCE-V0.2.md)); a **text type** (see "Text types" below) built only from fixed text, joins, and the three C token constructors `c_ident()`, `c_digits()` and `c_string()`. A computed `string` is refused wherever it meets the type (CWE-116), and so is a number: `int_to_str()` and an interpolated `int` are not fixed text here, because a negative number after `-` would join into `--`. **The promise:** data (anything that is not fixed text) is exactly one whole identifier, integer or string-literal token in the C a compiler reads, in every dialect of C (C11, C17, C23, GNU C; C++ is not in the promise, because the emitter produces only C): never code, never part of another token, never on a directive's line, never an argument of a macro that quotes, joins or re-reads it, never an argument of `asm`, an attribute or a pragma. **The rule is positive** (the full statement, the token set and every diagnostic are in "Fixed text of C source" below): (1) every piece of fixed text (a literal, or a `const` whose value is one) is a sequence of whole tokens of a listed set, read by one lexer from its first byte to its last, and whatever the lexer does not recognise is refused; (2) where two pieces of fixed text meet, the joined text must read as exactly the tokens the two pieces show apart; (3) where fixed text meets a constructor result, the token on the fixed side is a punctuator or a blank, and where it meets a value the compiler cannot read (a variable, a parameter, a field, an element, a function or closure result, a value of a type argument) it is a blank or a closed punctuator `( ) { } ] ; , ~` (also `[` at the start of the fixed text); two values the compiler cannot read never meet, unless the left one is a `CChunk`. A constant parameter is not fixed text here, and an `int` enters only through `c_digits()`. All CWE-116. **Every name is listed** (David, 10 December 2026): an identifier of fixed text is a word of the C vocabulary (`c_vocab_rows()` in `compiler/checker.cap`: the keywords, types, functions and macros the emitter writes, each with its reason; not `system`, `popen`, the `exec` or `printf` families, `puts`, or any reserved `__x` or `_X` name but `__auto_type`), a name that begins with `cv_`, or a `CAPSTAN_` macro of the program's own; and every `c_ident()` prefix begins with `cv_`, a namespace no C implementation, header or the runtime defines. So no name of the text is a macro the checker has not read, on any host. **What it does not promise:** that the C is the intended C (a listed runtime function may still be called with the wrong values); the expansion of the vocabulary's macros on a host where `tools/gen_c_macros.py --check` has not run (it checks them live in every configuration of the compilers it finds and says NOT CHECKED where it cannot); what generated C does with data that is one token (review rv17: an index, a length, a path; see CSOURCE-V0.2.md section 10, a question for David); macros given on the C compiler's command line; the constructors themselves; stage 0, which checks no sink rule. **Only the compiler writes C** (option A, David, 10 December 2026; see "The compiler's privileged modules" below): `CSource` and `CChunk` in any type or expression, the constructors `c_ident()`, `c_digits()` and `c_string()`, and the writers `dir_write_c()` and `arg_write_c()` are usable only in a module whose text the compiler pins; elsewhere they are refused (CWE-94), wherever the file is |
| `CChunk` | `CSource` that is empty or ends with a blank (a space, a tab, a line break, a comment) or a closed punctuator `( ) { } ] ; , ~`, which no token continues ([CSOURCE-V0.2.md](proposals/CSOURCE-V0.2.md)), so that anything may follow it: `"cap_add("`, `"x = 1; "`, a line with its line break. A value has the type only where the expression shows the separator: it ends with fixed text whose last token is one of those or is followed by a blank, or with a `CChunk` (a chunk does not end with an operator such as `=`, `*`, `%` or a sign: the next piece could begin with the rest of a longer one); so a constructor result, a `CSource` variable and fixed text ending in a letter are refused where a `CChunk` is wanted (an initialiser, an assignment, an argument, a `return`, a field, an element, a type argument; CWE-116), and `k += x` must leave `k` a `CChunk`. It says nothing about how it begins: a token or a `CSource` before it still needs a separator. A `CChunk` is a `CSource` wherever one is wanted; a `CSource` is never a `CChunk`, and `List<CChunk>`, `CChunk?` and function types that name it are not the `CSource` ones. `join()` of a `List<CChunk>` takes a fixed separator that is empty or ends with a separator byte, and gives a `CChunk` |
| `Bytes` | an immutable sequence of bytes 0..255, stored one byte each, that is **not text** (decision S2 of the sink types, section 3.1 of `docs/proposals/SINK-TYPES-S2-FILE-CONTENTS.md`). It is made by `bytes()`, `bytes_of_text()`, `bytes_of_list()` (of a `List<int>`, `List<ByteInt>` or `List<Tainted int>`) and `ByteBuffer.freeze()`, and has `len()` → `ByteInt`, `at(i)` → `ByteInt`, `slice(a, b)` → `Bytes`, and `==` and `!=` with another `Bytes`. **Bytes never become trusted text.** Nothing converts it to `string` or a text type, and the numbers read out of it are `ByteInt`, which never become `int` (see `ByteInt`); the one way to text is the decoder `text_of_bytes()`, whose result is `Tainted?`: it is not printed, interpolated, joined with `+`, compared with text, or passed to an escaper or validator (CWE-704), and it has no `[]`. **It is data, not a sink type:** no file, stream, command or query accepts it (`dir_write`, `dir_create`, `stdout_write`, `run`, `sql_query`); bytes reach a file only inside a declared format, as `FileBytes`. The transports take `Bytes` and nothing else (`tcp_send`, `udp_send`, `display_send`): the message is the protocol encoder's, and the peer is already chosen. So anyone may build `Bytes`, from any text or any numbers, as anyone may build a `string` |
| `ByteBuffer` | the growable sequence of bytes that becomes `Bytes`: made by `byte_buffer(capacity)`, with `len()` and `at(i)` (both `ByteInt`), `set(i, v)`, `push(v)`, `append(bytes)` and `freeze()`. It is not text either, is not compared, and no sink accepts it |
| `ByteInt` | a number computed from the content of `Bytes` or a `ByteBuffer` (review rv7). It is the same 64-bit integer as `int`, with the same operators, and a different type. **Constraints.** (1) The result of `at()` and `len()` on `Bytes` and `ByteBuffer` has type `ByteInt`. (2) A unary `-` or `~`, a binary arithmetic or bitwise operator and a `wrapping_…()` builtin with a `ByteInt` operand give `ByteInt`, a `Tainted int` as the other operand included; a comparison gives `Tainted bool`, because a `ByteInt` always counts as a labelled number (IMPLICIT-FLOW-V0.1 R2). (3) An `int` or a `Tainted int` is accepted wherever a `ByteInt` is wanted (a `ByteInt` variable, field, element, argument or `ByteInt?`). **No expression of type `ByteInt` is accepted where an `int` or a `Tainted int` is wanted**, and no type that holds one converts: `List<ByteInt>`, `Map<ByteInt>`, `ByteInt?`, `Box<ByteInt>` and `fn() -> ByteInt` are not `List<int>`, `Map<int>`, `int?`, `Box<int>` and `fn() -> int`, in either direction; `x += b` needs `x` to be a `ByteInt`; one type parameter is not bound to `int` and `ByteInt` at once. A `ByteInt` is not the result type of `main` (CWE-20): the exit status leaves the program, as `exit()` of one would. (4) A `ByteInt` is a position or a bound only in `at()`, `set()` and `slice()` of `Bytes` and `ByteBuffer`, and as the index of a `List<int>` or `List<ByteInt>` that is read, where the element read is a `ByteInt`; assigning to an element chosen by a `ByteInt` is refused, and so is a `ByteInt` as any other index, as a position in a string or in a list method, as a capacity, an exit code, `c_digits()` input or an argument of `run()`. (5) Text made from a `ByteInt` is never a `string`: `char_str(b)` and `taint_char(b)` give `Tainted`; `int_to_str(b)` and an interpolated `ByteInt` give `LogText`, digits for display that no validator reads back; an `Html` hole takes a `ByteInt` as it takes an `int`. **Semantics.** A `ByteInt` is evaluated exactly as the `int` it is, with the same safety stops; the type exists only at compile time. **Diagnostics.** A `ByteInt` where an `int` is wanted is `error[CWE-20]: type mismatch in …: expected int, found ByteInt`, with the rule and the decoder named; an assignment through a `ByteInt` index is `error[CWE-20]: cannot assign to an element chosen by a ByteInt`. **What this gives:** no operation takes a value out of `Bytes` and yields an `int` or a `string`, so text is not rebuilt from bytes with `char_str()`, and trusted text is not chosen by a byte (an index, a slice, a map key, a length), through locals, fields, collections, optionals, enum values, closures, generics, parameters or results, because the rule is the type of each expression and not an analysis of where values go. **What it does not give:** a program that branches on a byte chooses its own text (`if (b.at(i) == 47) { s = s + "/"; }`, or a loop that counts up to a `ByteInt`); that is the program's logic, as for every other type, and the reason sinks take their own types and not `string` (SINK-TYPES-V0.1, section 1) |
| `Arg` | one argument of `run()` (decision S3 of [SINK-TYPES-V0.1.md](proposals/SINK-TYPES-V0.1.md)); a **text type** (see "Text types" below) with three sources and no constructor from `string`: fixed text; a number; and `validate_ident()` output taken where it is made, `Arg? a = validate_ident(t);` (once the result is held as a `string` it is computed text). `int_to_str(n)` or an interpolated `int` joins an `Arg` only after non-empty literal text in the same expression (`"--lines=" + int_to_str(n)`; a named constant counts when it is declared non-empty, a constant parameter and another `Arg` do not), and otherwise is refused (CWE-88). It joins only with `Arg` and fixed text; computed text, `Tainted` and other text types are refused (CWE-88, CWE-116). It has no methods, is not compared, and never converts to `string`; `escape_log()` prints one. **An `Arg` value whose text the call does not show is refused by `run()`** in every position, an option's value included (decision S3a; see `run()`): in this version an `Arg` reaches a program only as fixed text, a `const Arg` included. `validate_ident()` output held as `Arg` is kept for when programs declare their interfaces. No other validator gives an `Arg`: `validate_path()` output is refused like any other `string`, and a file name taken from input cannot be an argument in this version |
| `JsonText`, `FileBytes` | the file formats of decision S2 ([SINK-TYPES-V0.1.md](proposals/SINK-TYPES-V0.1.md)) that are neither escaped text nor C source: a JSON document (written by `dir_write_json`) and binary data (written only by the writer of its maker's format: `dir_write_png`, `dir_write_bin`, `dir_write_asm`, `dir_write_cap`, `dir_write_exec`, or `arg_write` for the file the operator named). `FileBytes` is not `Bytes`: `Bytes` is data that no sink accepts, and nothing converts one to the other. Each is made only by its privileged encoder, `json_text(s)` or `file_bytes(s)`, which only a module of the compiler's privileged set may call (option A, see "The compiler's privileged modules" below; CWE-434 elsewhere). None takes `Tainted` (CWE-20): bytes of input are not written. `JsonText` joins with fixed text, numbers and `JsonText`, as `CsvText` does; `FileBytes` has no operations. At run time each is a string |
| `RelPath`, `PathName` | a name beneath a `Directory` ([SINK-TYPES-PATHS-V0.1.md](proposals/SINK-TYPES-PATHS-V0.1.md)). A `PathName` is one name; a `RelPath` is one or more names joined by `/`, which goes down and never up. A `PathName` converts to a `RelPath`, not the reverse. **No string names a place:** a path is made only by `validate_path()`, `validate_name()`, `arg_name()`, `path_join()`, or fixed text (a literal, a `const string`, a join of those) that the compiler's own run of the validator accepts, whole, where a path is required. `"../x"`, `"/etc/passwd"`, `"a//b"`, `"out/"`, `"NUL"`, `"x.txt:s"` and `"a\0b"` are refused at the literal (CWE-22; CWE-158 for the NUL, CWE-67 for a device); any other `string`, and `Tainted`, is not a path (CWE-22). `+` and `+=` are refused on paths (CWE-22); `==` and `!=` compare two paths byte for byte. `path_name(p)` is a `RelPath`'s last name, a `PathName`, and `path_parent(p)` the names before it, a `RelPath`, or none for a path of one name. A path may be printed and interpolated (the result is a `string`, never a path again); it is not passed to `run()` (CWE-88: what a path means to another program, which may run it or write it, is that program's interface, and `run()` declares none, decision S3a). **A name** is 1 to 255 bytes of valid UTF-8 in Normalization Form C (refused, never normalised, so the name the program holds is the name on disk), with no code point of general category Cc, Cf, Cs, Co, Cn, Zl or Zp and no space separator but U+0020; it holds none of `/ \ : * ? " < > \|`, does not begin with `-` or a space, does not end with a space or `.`, is not `.` or `..` and does not begin with `..` or `._`, and is not a Windows device name (`CON`, `PRN`, `AUX`, `NUL`, `CONIN$`, `CONOUT$`, `COM0`–`9`, `LPT0`–`9`, and `COM` or `LPT` with a superscript 1, 2 or 3, with or without an extension or spaces before it, in any case). It holds no character that a Windows best-fit ("A" API) conversion turns into a byte a name may not hold: a control, `"`, `*`, `/`, `:`, `<`, `>`, `?`, `\`, `|` or `.` (decision D9, the WorstFit attack: U+FF0F, U+00A5, U+263A and 60 more, from Microsoft's published best-fit tables, `tools/unicode/bestfit.py`); and under each code page its best-fit image does not begin with `-`, is not a device name (`ＮＵＬ`) and is not an 8.3 alias `NAME~N` (`PROGRA～1`). The Unicode data is UCD 15.1.0, the same tables in every implementation (`tools/unicode/gen_names.py`). Since Cf is refused, a name that needs ZERO WIDTH JOINER or NON-JOINER (U+200D, U+200C: some Persian and Indic spellings, emoji sequences) cannot be opened by name; `dir_list` still shows it. Confusable characters are outside what a path promises. At run time a path is a string |
| `S` | a `struct` (reference type) |
| `List<T>` | growable, bounds-checked list |
| `Map<T>` | map from `string` keys to `T`, iterated in insertion order. Keys are hashed with SipHash-1-3 under a random per-process key, so chosen keys cannot be made to collide (CWE-407). `set`, `get`, `has` and `remove` each take constant time on average whatever the size of the map (removal does not move the other entries), so a table that sessions are added to and removed from cannot be made quadratic (CWE-407); a removed key that is set again goes to the end of the order |
| `Grant<P>` | proof that policy `P` approved a request |
| `DisplayConnection`, `ShmAuthority`, `SharedMemory`, `MonotonicClock`, `Directory`, `Environment`, `StandardOutput` | opaque owned host handles (Linux; see host I/O below). Issued only in `main` or a test; cannot be compared with `==`, printed, converted to `int` or constructed; a closed handle stays closed |
| `NetAddress` | an IP address and a port ([SINK-TYPES-NETWORK-V0.1.md](proposals/SINK-TYPES-NETWORK-V0.1.md)); a host type with the same rules (no `==`, printing, conversion or construction), holding no resource. Made only by `net_address("...")` from a literal or `host_arg_address(i)`; no `string`, `Tainted` or `int` converts to it (CWE-918) |
| `T?` | optional: a `T` or `none` |
| `void` | function return type only |

There is no null. Only `T?` can hold `none`, and an optional must be unwrapped with
`if (let x = value) { ... } else { ... }` before use. A `T` converts implicitly to `T?`.
List and map elements cannot be optional, and optionals cannot nest.

## Declarations

```java
struct Point { int x; int y; Point? next; }
const int LIMIT = 100;
int add(int a, int b) { return a + b; }
policy CanEdit(User u, Doc d) { return u.id == d.owner; }
public policy Anyone(User u) { return true; }
protected(CanEdit) void edit(Grant<CanEdit> g, Doc d) { ... }
test "owners can edit" { assert_granted CanEdit(owner, doc); }
```

- No struct, function, policy, constant or enum may take a builtin's name (`hash`,
  `verify_password`, `escape_html`, ...): it would replace the builtin for the whole program,
  so a dependency could swap a check for its own (CWE-694). `run` is the one exception for now,
  because the native test harness and a few examples and tests use it as a function name; a
  replaced `run` can start nothing, but its launcher checks no longer apply.
- No parameter or variable of a function type may take the name of a builtin function (`run`
  included), of a function (a generic one included) or of a policy (`error[CWE-694]`): a call
  `name(...)` calls such a variable when one is in scope, so it would be called in their place.
  This covers the parameters of functions and closures, declared variables, and the bindings of
  `if (let ...)` and of a `match` case whose type is a function type. Only names the file can
  see count: another file's private function cannot be called here by its name, so a local of
  a function type may have it (and a call of the name is the local's). Stage 0, which has no
  types, refuses a parameter or variable whose written type is a function type and stops
  (CWE-694, status 101) where such a binding receives a function value. A variable of any other
  type may share such a name (`List<string> args`, `string url`, `int hash`): it cannot be
  called, so a call of the name is still the builtin or the function and the name alone is the
  variable, and nothing is read two ways. Such names are deliberately not reserved: reserving
  them would add no protection, and every builtin added later would break the programs that
  already use its name for a variable.
- No struct, enum, interface or type parameter may take a builtin type's name (`string`, `int`,
  `List`, `Map`, `Grant`, `Tainted`, `Secret`, `Html`, `Url`, `LogText`, `CsvText`, the host
  handle types, and `Opt`, `fn` and `to`, which generated names are spelled with):
  `error[CWE-694]`. The compiler takes the list from its own type tables, so a builtin type added
  later is reserved with it.
- No function, policy, constant, parameter or variable may take a builtin type's name either
  (`string`, `int`, `bool`, `void`, `List`, `Map`, `Grant`, `Tainted`, `Secret`, `Html`, `Url`,
  `LogText`, `CsvText` and the host handle types; from the same tables): `error[CWE-694]`. The
  parser reads such a word as a type wherever a statement may begin, so a function or variable
  with one would mean different things in different places. This covers the parameters of
  functions, methods, interface and impl methods, policies and closures, and the variables of a
  declaration, `if (let ...)`, a `for` loop and a `match` case. `Opt`, `fn` and `to` stay
  available for these, and fields, methods and enum variants may be spelled like a builtin type
  or function: they are written only after a `.`, in a `case` or in an initialiser.
- Top-level names are unique across the whole program: a struct, enum, interface, function,
  constant or policy name may be declared once, generic or not, exported or private, in whichever
  file. `private` limits who may refer to a name; it does not let another file declare the name
  again. A second declaration is an error ("declared more than once"), so a name always means one
  declaration, and a call can never be checked against one declaration and run another.
- **Constants have a value before they are read.** Before `main` runs, the constants get their
  values one after another: Seachest's own first, then the program's in the order they are
  declared (the files in the order they are loaded: those named on the command line, then each
  imported file where an import first names it). An `int` or `bool` constant whose initialiser
  is a literal (`const int LIMIT = 100;`, `const int SEP = ',';`, `const bool DEBUG = false;`),
  or an `int` constant whose initialiser is `-` applied to an integer literal
  (`const int NONE = -1;`, but not `-0x8000000000000000`, whose negation overflows), has its
  value from the start. The initialiser of any other constant is ordinary code and may
  call functions, and it may read only constants that already have a value, whether it names
  them or reaches them through anything it may call: functions, methods, instances of generics,
  interface methods, policies (`authorize`, a protected function), the hash builtins, and
  closures, which are counted where they are created (creating a closure counts as calling it,
  so a call through a function value needs no rule of its own). Reaching a constant declared
  later, or the constant being initialised, is `error[CWE-457]`, so no cycle among constants
  compiles; an initialiser cannot name a later constant at all ("unknown variable"). No order
  is decided at run time. The check is made on the whole program after instantiation, so the
  functions an initialiser may reach are exactly the ones the compiled program can call.
- `sensitive struct Record { ... }`: fields of a sensitive struct can only be read or changed
  in protected functions, policies and tests, so every path to the data needs a grant (CWE-862).
  Values can be created and passed around anywhere.
- `public struct Page { ... }` and `public enum Notice { ... }` record that a type's contents may
  be served without authorisation (a page title, a product listing). Behind a public route the
  fields of any other struct, and the payload and variant of any other enum that carries values,
  can be reached only under a grant (R3, below). A public struct or enum, and everything it holds,
  carries only data the program wrote itself (input labels, below). `public sensitive struct` is
  refused. An enum without payloads (`enum Colour { Red, Green }`) is a plain value and needs no
  declaration.
- `opaque struct Vault { int secret; }` makes every field private to the defining
  source file. Only code in that module can read, write or initialise those fields; imported
  callers must obtain values through module-defined factories and use exported operations.
  Imported callers cannot use a struct literal to construct an opaque value, even when the
  opaque struct has no fields.
  `sensitive` and `opaque` may both modify a struct declaration, in either order. An opaque
  struct is still a reference type; this modifier does not provide unique ownership, borrowing
  or lifetime safety.
- `opaque enum Result { Ok(int v, bool approved), Error(string why) }` (or `public opaque enum`)
  lets only the defining source file construct the enum's values: `Result.Ok(1, true)`,
  `Result.Error("x")` and a variant without values alike are refused elsewhere (CAP-PRIVATE).
  Other files may hold, pass, return and `match` the values the module gives them. So a module
  whose results carry a status it vouches for (Seachest's approved-service indicator) cannot have
  a result forged. Every enum Seachest declares is treated so whether marked or not, and its
  result enums in `api.cap` are marked `opaque`. The enums the compiler generates for closure
  types belong to no source file and are never refused. Stage 0 (`bootstrap/capstan0.py`) checks
  no module privacy at all (CAP-PRIVATE): it exists only to build the compiler, which then checks
  every program, its own sources included.
- `data enum Json { Null, Num(int n), Arr(List<Json> items) }` (also after `public` and `opaque`)
  declares an enum whose values are data, not outcomes: they are not results under the
  ignored-results rule (CWE-252, "Ignored results" under "Statements"), so a parser may drop a
  half-built tree on an error path and a caller may ignore a field. A `data enum` is still an
  obligation type if a field of one of its variants is or contains one (`data enum Reply {
  Done(Result<int, string> r) }`), as a struct is by its fields. A field of a plain enum counts too, so an enum
  a data enum holds is marked `data` as well if it is data (`data enum Kind { A, B }` for
  `data enum Tok { K(Kind k) }`). `data` is a word only directly
  before `enum`, and stays free as a name (David's decision of 23 December 2026: data enums are
  marked, so that an unmarked enum keeps the strict rule).
- **Module visibility** (V0.5-DESIGN.md section 6, with `export` as the keyword, David's decision
  of 8 December 2026). Each source file is a module. A top-level struct, enum, interface,
  function, constant or policy is private to its file unless it is declared `export`
  (`export struct Point { ... }`, `export int area(Point p) { ... }`); `private` may still be
  written for emphasis. A reference from another file to a private declaration (by type, call,
  `new`, constant, enum value, policy in `authorize`, `protected(...)`, `Grant<...>`, a route or a
  test, or interface in a constraint or impl) is `error[CAP-PRIVATE]`.
  - **An exported declaration exposes no private type** (`exported 'Pub' exposes the private type
    'Vault'; export it too, or keep 'Pub' private`). What is checked is everything another file
    can see of it: the result and parameter types of an exported function or policy; the type of
    an exported constant; the fields of an exported struct; the parameter and result types of its
    **methods**, which are exported with the struct (the error names the struct); the payloads of
    an exported enum; the method signatures of an exported interface; the bounds of the type
    parameters of any of these (`T: Hidden` exposes the interface `Hidden`); and the methods of an
    impl other files can select (its interface is exported and its header names no private type).
    A type is looked through, so `List<Vault>`, `Vault?`, `Map<Vault>`, `Box<Vault>` and
    `fn(Vault) -> int` all name `Vault`. Two things other files cannot reach may keep private
    types: the fields of an `opaque` struct and a `private` field (their methods are still held
    to the rule), and an impl whose type or interface arguments name a private type (no other file
    can ask for it).
  - **Uses are checked as well as names.** Where a call or a constant is resolved, and where a
    value is used through its type (a method call, a field read or write, `new`, an enum value, a
    `match`), the declaration must be visible from the file of the use, whatever route the value
    took: a result, an inferred type argument, an `if (let ...)` name, a pattern binding. So if a
    private type did escape a module, another file could hold the value and pass it back, and
    nothing more. A program that breaks the rule above is reported at the exported declaration
    and at each such use.
  - **Local names come first.** A parameter, a local variable, a closure parameter, an
    `if (let x = ...)` name or a pattern binding hides a top-level name from its declaration to
    the end of its scope, and a type parameter hides a type name throughout its declaration; a
    private declaration of another file with that name is then simply not what the name means,
    and nothing is reported. This includes a local named like another file's private constant,
    although a constant this file can see may still not be shadowed. A call `name(...)` means the
    local only if the local is a function value; otherwise it is the top-level function, private
    or not. Top-level names themselves remain unique across the program (above;
    `docs/proposals/MODULE-PRIVATE-NAMES-V0.1.md` proposes changing that).
  - A generic's instances are not checked again, so a file may instantiate an imported generic
    with its own private type; an instance cannot be reached by any other route, because its name
    cannot be written (see "Generated names cannot be written" under generics).

  `export` is not `public`: `public struct`, `public enum` and `public policy` keep
  their meaning (data or a decision that may be served without authorisation), and the two are
  independent. Seachest keeps its own boundary (below). The entry point may stay private.
- Seachest's boundary: a function or constant declared in `lib/seachest/` outside its
  public API file, `api.cap`, is visible only to Seachest's own files and its tests
  (`tests/seachest/`); a use from anywhere else is `error[CWE-284]`. The hash and password
  builtins reach Seachest through code generation, not through a call the program wrote.
  A file is one of Seachest's files only when its text is the text the compiler pins for its
  name, wherever it is and however its path is spelt; "source files in `lib/seachest/`" below
  means these files. A file directly in a `lib/seachest/` directory that is not Seachest, and a
  file Seachest would run (one its files import, or the `builtins.cap` beside its `api.cap`)
  that is not Seachest, are refused with `error[CWE-494]`, as is a declaration outside
  Seachest of a function the hash and password builtins compile to (`seachest_builtin_hash`,
  `seachest_builtin_hash_verify`, `seachest_builtin_hash_password`,
  `seachest_builtin_verify_password`, `seachest_builtin_needs_rehash`).
- A struct field may be prefixed with `private`, for example
  `struct Vault { private int key; int label; }`. A private field may be read, written or
  initialised only by source code in the same defining file (module). Imported callers cannot
  inspect it or supply it in a struct literal. The defining module can expose validated factory
  functions and methods that return or operate on the opaque value. Fields remain public by
  default for source compatibility; private methods and friend declarations are not supported.
  This is module encapsulation, not ownership or lifetime safety: a module's own code remains
  responsible for preserving its private invariants.
- `linear struct Ref { Obj obj; }` declares a resource that must be given back exactly once
  (K1.1): a reference count taken, a device enabled, a mapping or an interrupt requested. Every
  value of a linear struct must be released exactly once on every path, including early returns,
  `break` and `continue`. A value is released by moving it: passing it to a function parameter,
  returning it, or using it to initialise or assign another variable. A method borrows its
  receiver (`self`) and cannot release it. Keeping a value past the end of its scope or a return,
  overwriting it, or discarding a call's result is `error[CWE-772]`; releasing it twice, or inside a
  loop that may run again (in its body; in a `for` step, which runs after every iteration, including
  one that ends in `continue`; or in a `while` or `for` condition, which runs before every iteration
  and is also the way out), is `error[CWE-1341]`; using it after release
  is `error[CWE-672]`. A
  value released on one branch of an `if`, `match`, `&&` or `||` but not the other does not
  compile. `T?` of a linear `T` is unwrapped with `if (let ...)`, which releases the optional.
  Only the defining module may create a value with a struct literal or end one with the built-in
  `destroy(v)`, which generates no code. This is a compile-time discipline: values remain
  collected references at run time, and stage 0 (`bootstrap/capstan0.py`) performs none of these
  checks; it only runs programs the checker has accepted.
- **Linearity is never lost (A2, A3).** A value that contains a linear value is itself linear and
  follows every rule above: an enum one of whose variants carries a payload holding a linear
  value (`Result<Ref, E>`, `Received<T>` with a linear `T`, a recursive `Chain`), and a linear
  struct with a field holding one. A linear value may sit directly, or as `T?`, in a local
  variable, parameter, result, enum payload or field of a **linear** struct, and nowhere else: a
  field of a plain struct (declare the struct `linear struct` instead), a list or map, a
  constant, a closure's captures (CWE-772), or a payload of a list type cannot hold one. A
  generic instance that would put one there (`Box<Ref>` of a plain `struct Box<T>`,
  `List<Result<Ref, E>>`) does not compile; generic bodies are checked again for each instance,
  so one that copies, drops or keeps its `T` fails for a linear `T`. Linear enums carry values and
  so cannot be compared; linear values cannot be printed.
  - Putting a linear value in an enum value or a new linear struct (`Result.Ok(r)`,
    `new Lease{main: r}`) moves it.
  - A `match` on a linear enum consumes it. Each case binds the linear values its variant carries
    as new obligations, released in that case like any local; an `else` branch may not stand for
    a variant that carries one (CWE-772). `?` moves the `Ok` payload out (and `e?;` therefore
    leaves an `Ok` payload unreleased and does not compile) and returns the `Err` payload.
  - In the module that declares a linear struct, `Ref r = h.f;` (or passing, returning, matching
    or `if (let ...)` on `h.f`) moves the linear field `f` out of the variable `h`. `h` is then
    open: it cannot be used, passed or returned as a whole, moving the same field again is
    CWE-1341, and it is ended by `destroy(h)` once every linear field has been moved out; assigning
    `h.f = v` puts a moved field back, and when every field is back `h` is whole again.
    `destroy(h)` while a linear field is still in it is refused (CWE-772), as are moving a field
    out of a borrowed `self` (CWE-1341), out of a temporary, or in another module (`CAP-PRIVATE`),
    and assigning a linear field that may still hold a value. Plain fields of `h` can be read, and
    methods called on `h.f` borrow it, while `h.f` is still in `h`.
- `lockable struct Stats { int rx; }` declares data guarded by its own lock (K1.2). Its fields
  can be read or changed only inside `locking (s) { ... }` on the same variable or field path
  `s`; anywhere else, including under another object's lock, is `error[CWE-667]`. The lock is
  released on every way out of the block, so a missing or unbalanced unlock cannot be written.
  Taking a lock already held on the same path is `error[CWE-833]`; reassigning the locked path
  inside its own section is `error[CWE-667]`; an empty section is warning `CWE-585`. Fields of a
  lockable struct are plain values (`int`, `bool`, strings, `Tainted`), other lockable structs
  (each has its own lock), optionals of these, or enums whose every payload is one of these,
  recursively; this includes instances of generic enums such as `Result<int, string>`. Anything
  else is `error[CWE-667]`: an ordinary struct, a collection, a function type (its closures can
  capture references), or an enum or optional that carries one at any depth, since reading it
  under the lock and matching on it outside would hand out a reference to protected data. So no
  reference to protected data leaves the lock. Methods take `locking (self)` like any other
  code. Capstan has no threads yet: the lock has no run-time effect and the section compiles to
  its body. Aliases are not tracked, so two names for one object are two paths, but they cannot
  be locked one inside the other: taking a lock while one of the same type is held, directly or
  through a call, is `error[CWE-833]` (below), whichever names are used.
- `lock_order Inode < Page < Stats;` declares the order in which locks of lockable types may be
  taken (K1.4). While a lock is held, another may be taken only if every held type is declared
  before it; this applies through calls and struct method calls too, since each function's
  summary lists every lockable type it or its callees may lock. Taking two locks of the same type,
  or of types with no declared order, or against the order, is `error[CWE-833]`, as is a cycle
  among the declarations. A policy may not take locks, directly or through calls (CWE-833): it is
  evaluated under its caller's locks wherever it is checked.
- `enum Shape { Circle(int r), Empty }`; values are written `Shape.Circle(3)` and `Shape.Empty`.
  `match (s) { case Circle(r) { ... } case Empty { ... } }` must handle every variant or end with
  `else { ... }` (CWE-478). Enums without values can be compared with `==`.
- Methods are declared inside a struct and called as `value.method(args)`; the receiver is available as `self`.
  Methods get no extra access: on a sensitive struct they still need a grant to read fields.
- `import "lib/util.cap";` loads a file once, relative to the importing file; no `..` or absolute paths. An imported module cannot declare `main` (CWE-250): the entry point, and with it the issuers of host authority, is in a file named on the command line. A file is read beneath the directory that holds the file that imports it, never through a link. A module reached through a symbolic link (a vendored library or a `lib` directory that is a link) is therefore refused; copy it, or name its directory with `--root`.
- `import std "utf8";` loads a module of the standard library (T1): the file `utf8.cap` in the
  directory given by `capstanc --stdlib DIR`, which `bin/capstan`, stage 0 and `capstan lsp` set to
  their own `lib/std`. A module name is lowercase letters, digits and `_`, starting with a letter,
  at most 64 bytes (otherwise `error[CWE-22]`). Without `--stdlib` the import is an error, never a
  guess, and no environment variable sets the directory, so the environment cannot substitute
  other code for the library. Standard-library modules import each other the same way.
- **Constant parameters.** A function or method parameter declared `const string` accepts only
  text fixed at compile time:

  ```java
  int query(Database db, const string sql, int id) { ... }
  query(db, "SELECT name FROM users WHERE id = ?", id);   // accepted
  query(db, "SELECT " + column, id);                      // error[CAP-CONST]
  ```

  The argument must be a string literal, a `const` whose value is constant text, a `+` of those,
  or the calling function's own constant parameter. A local variable, a field, the result of any
  call and an interpolated string are refused, whatever they hold. A constant parameter cannot be
  assigned to, so it can be passed on as one. This is the rule `sql_query()` has for its query
  text, made available to libraries: what reaches the parameter was written by a programmer,
  whatever the program read at run time. It is checked at each call, on the argument expression
  alone, and has no run-time cost. Only `string` can be constant, and policies do not take
  constant parameters (`error[CAP-CONST]`). See
  [SINK-TYPES-V0.1.md](proposals/SINK-TYPES-V0.1.md), decision S5.
- Every variable must be initialised where it is declared.
- Every field must be given a value in `new S{field: value, ...}`.
- A variable may not shadow a variable or constant from an enclosing scope. A constant that is
  private to another file is not in scope, so a local may have its name (module visibility, above).
- A non-void function must return on every path.
- The program entry point is `int main()` or `void main()`.

## Generics

```java
struct Box<T> { T value; T get() { return self.value; } }
struct Pair<A, B> { A first; B second; }
enum Result<T, E> { Ok(T value), Err(E error) }
T first_of<T>(List<T> xs, T fallback) { if (xs.len() == 0) { return fallback; } return xs[0]; }

Box<int> b = new Box<int>{value: 41};
Pair<string, int> p = new Pair<string, int>{first: "a", second: 1};
string s = first_of(names, "nobody");     // first_of<string>, inferred
```

- A struct, enum or function may declare up to 8 type parameters after its name. A generic
  struct's methods are generic in the struct's parameters. Policies and constants are not generic.
- A value of a generic enum names its instance, `Option<string>.Some("ada")`, or leaves it to
  inference, `Option.Some("ada")`; `match` is unchanged (`case Some(v)`).
- A generic type is written with its type arguments: `Box<int>`, `new Box<int>{...}`. At a call
  they may be left out when the call's value arguments determine every type parameter, consistently
  (V0.5-DESIGN.md section 2): `first_of(names, "nobody")`. The type the result is expected to have
  does not count, so `List<int> e = empty();` is an error; write `empty<int>()`. Inference sees the
  types of literals, locals, parameters, fields, method and function results, collection
  operations and common builtins. An enum value may also take its type arguments from its payload
  or from the type it is expected to have (a declaration, an assignment, a `return`, a parameter):
  `Option<int> o = Option.None;`. In an expression, `name<...>(` is a generic call
  only if every token between the brackets is a type word, a capitalised identifier, `<`, `>`, `,`
  or `?`; otherwise `<` and `>` are comparisons, so `f(a < b, c > (d))` is unchanged.
- **Instantiation.** Before any other check, every use is instantiated into an ordinary
  declaration named after its type arguments: `Box<int>` is the struct `Box$int` (its method
  `get` is `Box$int__get`), `Result<int, string>` is the enum `Result$int$string`,
  `first_of<string>` is the function `first_of$string`. Diagnostics
  write them as written in source (`Box<int>`, `Box<int>.get`). A builtin type is spelled by its
  name, a wrapper by its name, `$` and its argument (`List$int`, `Opt$int`), and `Html` by
  `Html$0` and its category (`Html$0` for `Html`, `Html$0Flow` for `Html<Flow>`, `Html$0Url` for
  `Url`): no written name starts with a digit, so `Html$0Flow` differs from `Html` followed by a
  type called `Flow`, and two different function types never share a name.
  **Generated names cannot be written.** Every declaration the compiler makes after parsing
  (these instances, an impl's methods, the enum, functions and dispatcher a function type is
  lowered to, the placeholders generics are checked with, the locals of a rewritten `?`) has a
  `$` in its name, and no identifier can contain `$`. So a program can neither name, call,
  construct or match on such a declaration nor declare something that collides with it: what a
  program can reach is what it declared, under module visibility. The one made-up name without
  `$` is a method's function, `Struct__method`, which comes from a declaration the program wrote,
  obeys module visibility and may be called by that name. The C backend writes a generated name
  as `0`, then the name with each `_` doubled and each `$` as `_S` (no written name starts with a
  digit, so the two cannot meet); the native backend keeps the name. Every instance is then checked, and compiled by either backend, exactly as if
  it had been written by hand, so every rule in this reference applies to it: a type argument
  keeps its meaning (`Box<Tainted>` holds untrusted text, `Box<Secret>` a credential), a
  `Grant` cannot be stored through a type argument, a linear value only where it could be written
  directly (an enum payload, a linear struct's field; see linear structs), and the modifiers of a
  generic struct (`sensitive`, `opaque`, `public`, `linear`, `lockable`, private fields) apply to
  every instance. An instance belongs to the file that declares the generic, for `private`.
- **Checked once for every T.** Each generic is also checked with every type parameter standing
  for a type that supports only what all types support: it can be stored, passed, returned,
  wrapped in `T?` and kept in collections, but not combined with `+` or other operators, compared,
  printed, constructed or given fields. So a generic's body is valid for every type argument,
  errors are reported in the generic itself (naming `T`), and a generic that is never used is
  still checked. Instances are then also checked as written out, so rules that depend on the
  actual type (a `Grant`, a linear value, `Tainted`) still apply to each use.
- A type parameter cannot be constructed (`new T{...}`) or called.
- An instance whose name is already declared, or that two different instantiations would share,
  is an error. At most 256 instances of each generic (4,096 in all), and type arguments nested at
  most 32 deep (V0.5-DESIGN.md section 4): a generic that
  instantiates itself with a larger type (`grow<List<T>>` inside `grow<T>`) is `error[CWE-400]`.

## Interfaces

```java
interface Comparable<T> { bool less(T self, T other); }
impl Comparable<int> for int { bool less(int self, int other) { return self < other; } }
T maximum<T: Comparable<T>>(T a, T b) { if (a.less(b)) { return b; } return a; }
```

As in V0.5-DESIGN.md section 3:

- `interface I<P...> { R m(params); ... }` declares method signatures. `impl I<A...> for X { ... }`
  supplies them for one type `X` (any type: `int`, `string`, a struct, an instance such as
  `Box<int>`). The impl must define exactly the interface's methods, each with the interface's
  signature after substituting `A` for `P`, and each method's first parameter is the implementing
  type. A type has at most one impl of an interface (`I<A>` for `X`); a second is an error, so
  dispatch never depends on declaration order. Impls are not generic yet.
- A type parameter may be constrained: `T: I<T>`, or several with `+`. Its constraints are the
  only operations a generic body may use on it: `x.m(...)` on a value of type `T` calls the
  constraint's method (a method of the same name elsewhere does not count, and two constraints
  declaring it make the call ambiguous). Each instance resolves the call to the impl for its
  type and calls it directly; there is no runtime dispatch. Every instantiation checks that its
  type arguments implement the constraints.
- Impl methods are checked like any function (so an impl for `Secret` cannot print it). Outside a
  generic they are not callable as methods (`3.less(4)` is an error); they are reached through
  constraints.
- An interface method borrows its receiver, as an ordinary method borrows `self`: calling it leaves
  the value with its owner, and the impl cannot release it. Writing `take` before the receiver
  (`void close(take T self);`) makes the method consume it instead, which matters for a linear
  type: the call releases the value and the impl must release it exactly once. Each impl repeats
  `take` exactly where its interface has it. Elsewhere `take` is an ordinary name.

## Result and `?`

```java
enum Result<T, E> { Ok(T value), Err(E error) }
Result<int, string> two_digits(int a, int b) {
    int hi = digit(a)?;
    int lo = digit(b)?;
    return Result.Ok(hi * 10 + lo);
}
```

As in V0.5-DESIGN.md section 5, `e?` takes a value of an instance of the program's generic enum
`Result<T, E>` (declared as above, variants `Ok` and `Err`). If it is `Ok(v)`, the expression is
`v`; if it is `Err(x)`, the enclosing function returns `Err(x)`. The function must return a
`Result` with exactly the same error type; nothing is converted. `?` on an optional is an error
(unwrap optionals with `if (let ...)`). The standard library declares this `Result` once, in
`std/core` (`import std "core";`), and its modules that report errors use it; top-level names are
unique across a program, so a program that imports one of them uses that declaration and does not
declare its own.

There is no hidden control transfer: before checking, the statement is rewritten into a local
holding the operand, a `match` whose `Err` arm returns, and an `Ok` arm holding the statement and
the rest of the block, and that is what is checked and compiled. So `?` may appear in a
declaration, an assignment, an expression statement, a `return` or an `if` condition, but not in
a loop's condition or step (they run more than once), and not where moving the operand ahead of
the statement would change what runs or in which order. Nothing that can have an effect or trap
may be evaluated before it: `add(g(), d(1)?)` is refused because `g()` runs first, and
`xs[i] + d(1)?` because the index can trap. Only a literal, a name, a field of a name or `!` of
one may come before. Nor may it stand on the right of `&&` or `||`, which may not run at all
(`ok && d(1)? > 0`): write an `if`. Several `?` in evaluation order are fine
(`add(d(1)?, d(2)?)`).

`e?;` on its own propagates an `Err` and drops the `Ok` value, which is allowed unless that value
is itself an enum (CWE-252, "Ignored results" under "Statements"). A `Result` itself is never
dropped: a call statement whose value is one is an error.

## Function types and closures

```java
int offset = 4;
fn(int) -> int add_offset = |int x| x + offset;
fn(int, int) -> int mul = |int a, int b| -> int { int p = a * b; return p; };
fn() -> string hello = || "hello";
int apply_twice(fn(int) -> int f, int x) { return f(f(x)); }
```

As in V0.5-DESIGN.md section 7:

- `fn(P...) -> R` is a function type. A closure is `|P a, ...| expression` or `|P a, ...| { ... }`,
  with its result type written after the parameters (`-> R`) or taken from the function type
  where it is used (a declaration, an assignment, a `return`, an argument, including an argument
  of a generic function whose earlier arguments determine its type parameters).
- A closure captures, by value, every local it uses: a snapshot of scalars and strings, a copy of
  the reference for structs and collections (the object stays shared). Assigning to a captured
  variable inside the closure is an error. A closure cannot capture a `Grant` (CWE-613) or a
  linear value (CWE-772); captured `Tainted` and `Secret` values keep their types.
- Names in a closure follow the rule of every other scope: neither a closure's parameter nor a
  variable declared in its body (by a statement, `if (let ...)`, a `for` loop or a `match`
  case, in the closure or in a closure nested in it) may reuse the name of a variable that is
  in scope where the closure is written (`error[CAP-SHADOW]`).
- A function value is called through a local variable or parameter, `f(x)`; there is no
  conversion from named functions or anything else, and function values cannot be compared
  (`==` and `!=` are `error[CAP-CLOSURE]`). **A function value can only be called.** A closure
  expression is the only thing that makes one, and `match` on one is `error[CAP-CLOSURE]`, so
  what a closure captured cannot be read or changed from outside it, in its own file or another.
- **How it compiles.** The whole program is known, so function types are defunctionalised before
  checking: each function type becomes an enum with one variant per closure of that type, holding
  its captures, and a call becomes a `match` that calls the closure's code. There are no code
  pointers, so every rule in this reference, both backends and the collector apply unchanged.
  The enum, its variants, the closures' functions and the dispatcher have generated names, which
  no program can write. Two different function types never share an enum (`fn(Html<Flow>) -> int`
  and `fn(Url) -> int` are two types); if two would be spelled alike, the program is refused
  (`error[CAP-CLOSURE]`). The enum has one more variant, which nothing builds; the dispatcher has
  no case for it, so a value of it would stop the program with CWE-617 (exit 101) on either
  backend at any optimisation level.

## Proposed reference values and object identity

**Status:** research target semantics. These rules are not yet part of the supported language subset; they become normative only after the compiler, list/collection operations and runtime allocator/collector have a demonstrated implementation correspondence.

Struct values are intended to be references to heap objects, not inline copies of their fields.

- Each evaluation of `new S{...}` creates a fresh logical object identity. The identity is distinct from every other object identity, including identities whose storage has previously been reclaimed.
- Assignment, parameter passing, return, field storage and collection storage copy the reference value. They do not clone the referenced object.
- Field reads and writes operate on the object denoted by the reference. All aliases to the same identity observe the same field mutations. A method's `self` receiver is an alias to the receiver object.
- Struct identity is not exposed as a general `==` or `!=` comparison; those operators remain unavailable for structs. Identity is used internally where the language contract requires it, including policy-grant role binding.
- Object lifetime is managed by the runtime. Source programs do not explicitly free objects. An object reachable from a live variable, parameter, global, or another reachable object's fields or collection entries remains valid. Once unreachable, its storage may be reclaimed. Reuse of physical storage creates a new logical identity; it must never make an old reference denote a different object.
- Safe source code cannot manufacture an object reference from an integer, perform pointer arithmetic, or dereference a reclaimed object. An invalid or stale reference is never a valid source-language value.

These are language-level semantics. They do not prescribe a particular collector or object layout. A runtime implementation must preserve them across allocation, collection, compiler lowering and native execution.

## Concurrency: the blocks effect

**Status:** not yet stable. Part A6 of the concurrency plan
(`docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md` §4.1, under David's decisions D2 and D23 of
10 December 2026). An actor never waits: a behaviour runs to completion on a worker thread, and a
call that waits for the outside world would hold the worker, starve the scheduler and, with
request-reply, could deadlock the program (CWE-833). The rule: **nothing reachable from an
actor's constructor or behaviours may block.** Sequential programs keep their
blocking builtins (D23). The checker computes what the rule needs (`blocks_summaries` in
`compiler/checker.cap`) and applies it to the constructor and every behaviour of every actor (actor
Main's constructor within the limits below); a breach is
`error[CWE-833]` naming the chain of calls to the waiting builtin. Nothing changes at run time.
Stage 0 performs none of this.

- **Builtins.** Every builtin is classified, and `tests/blocks/builtins.txt` records the class of
  each. A builtin *blocks* if it may wait for the terminal or a standard stream (`read_line`,
  `read_bytes`, and `print`, `println`, `flush` and `stdout_write`, because a write to a full pipe
  waits), a file or directory (the root issuers `host_start_directory`, `host_temp_directory`,
  `host_arg_directory` and `host_arg_parent`, `dir_*` except `dir_error`, `arg_write` and
  `arg_write_c`; the removed `read_file`, `write_*_file`, `workspace_*` and string
  `host_directory` keep their class while their names are reserved), another process or a database (`run`,
  `sql_query`), the display server (`host_display`, `display_send`, `display_receive`,
  `display_read_fd`, `host_shm`, `shm_create`, `shm_write_pixels`), the network (`tcp_connect`,
  `tcp_send`, `tcp_receive`, `udp_send`, `udp_receive`), the entropy source
  (`os_random_bytes`, `hash_password`, which draws a salt), the closing of a host handle
  (`host_close`) or the end of the process (`exit`, which flushes standard output). Every other
  builtin computes, reads memory the runtime already holds, or reads a clock, and does not block.
  A builtin the classification does not name counts as blocking: the rule fails closed, and the
  test fails until the new builtin is classified.
  A policy never blocks: it may not act on the world (CWE-862), and every builtin that blocks
  does.
- **What a function may run.** A function or policy blocks if anything it may run blocks, to a
  fixed point: calls (methods, generic instances and interface methods are resolved to their
  function by then), the policy of a protected function, `authorize` and the test assertions,
  Seachest's function behind a hash builtin (so `hash_password` blocks through Seachest's seeding
  of its generator), and a closure where it is created. Counting a closure where it is created is
  sound because a function value is NotSendable: every closure an actor calls was created by code
  the actor itself runs, or is held by a constant.
- **No actor reads a constant that can hold a function value.** A constant is an object, so code
  other than its initialiser can store a closure into one (`HS.push(...)` on a
  `const List<fn(int) -> int>`, or an assignment to a struct constant's function field), and no
  summary follows that store. So no actor, actor Main included, may read a constant whose type
  can hold a function value (through optionals, lists, maps, struct fields and enum payloads):
  `error[CWE-567]`, with the chain of calls to the read. Sequential programs keep such constants.
  As defence in depth, a read of one also counts as running everything its initialiser may run.
- **Actor Main's constructor may wait, within two limits.** Before its first spawn no other actor
  exists, so a wait there can neither deadlock nor starve another actor, and A8 lets it call
  `exit()` and the host-authority issuers, several of which block. So the waiting calls it makes
  itself are allowed, but: (1) every closure it creates, directly or through anything it runs,
  must not block, since a closure can be kept in Main's state and run later by a behaviour; and
  (2) no waiting call may be reachable after its first spawn. Rule (2) is static and checked (A11,
  "budgets, spawning and actor Main", below); the runtime therefore need not hold spawned actors back until the
  constructor returns. Main's behaviours are checked like every other actor's. (David's decision 17
  of 13 December 2026, #1094.)
- **Waiting loops.** A loop that waits (an event loop around `display_receive`, as programs on
  `lib/watch/` write) blocks through the builtin it waits in; `lib/watch/` itself only computes
  how long to wait.

`capstanc check --blocks files...` checks the program and then prints one line
`blocks builtin NAME: blocks|does not block` for every builtin, and one line
`file:line: blocks f(), which calls g(), which calls read_line() at file:line, which may wait`
for every function and policy that may block (a closure is shown as `a closure`, an instance with
its type arguments), then `blocks unclassified builtin: blocks`, showing that a builtin the
classification does not name counts as blocking. `tests/blocks/table.cap` covers each way a
blocking call can be reached. `capstanc check --blocks-as-actor FUNCTION` and
`--blocks-as-main-new FUNCTION` apply the rule, through `check_no_blocking`, to one function as if
it were an actor's behaviour or actor Main's constructor, so the rule is tested before actors
exist. Only one query flag is accepted at a time.

## Concurrency: sendable classification

**Status:** not yet stable. Part A4 of the concurrency plan
(`docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md` on `lane/runtime/concurrency-plan`, with
David's decisions D1, D18, D24 and D25 of 10 December 2026, and decision 1 of 11 December 2026
(`docs/architecture/DECISIONS-2026-12-11.md`), which makes `Secret` Move). The checker
computes the classification (`sendable_type`, `sendable_expr` in `compiler/checker.cap`), and
`capstanc check --sendable` reports it. Every parameter of an actor's constructor and behaviours must
be sendable (A9). Stage 0
(`bootstrap/capstan0.py`) performs none of these checks.

Every type is in exactly one class. The class of a type is the join, in the order
Static < Copy < Move < NotSendable, over every type reachable from it through fields, variant
payloads, elements and optionals, after generic instantiation (a generic instance is classified
as the concrete type it is). Each reachable type is visited once, so recursive types need no
special rule. Anything not named below is NotSendable: the classification fails closed.

| Class | On send | Types |
|---|---|---|
| Static | the receiver may be given the same value: it is immutable and has no identity | `int`, `bool`, `Tainted int`, `Tainted bool`, `ByteInt` (label kept), an enum none of whose variants has a payload, an optional of these; a string literal as an expression |
| Copy | deep-copied into the receiver's heap; aliasing and cycles inside the value preserved | every plain or `public` struct, an enum with payloads, `List<T>`, `Map<T>`, `string`, `Tainted` (label kept), `Html`, `LogText`, `CsvText`, `Bytes`, `NetAddress` (an address and port, holding no resource; the authority is the `TcpAuthority` or `UdpAuthority` made from it), provided every reachable part is Static or Copy |
| Move | handed over by identity, never copied; the sender must give it up. The linear runtime objects below do so by being linear; a host handle or a `Secret` by the rules below | the host authorities and owned host handles (`Directory`, `Environment`, `TcpAuthority`, `UdpAuthority`, `TcpStream`, `UdpChannel`, `NetDeadline`, `ShmAuthority`, `SharedMemory`, `DisplayConnection`, `StandardOutput`, `MonotonicClock`, `BootClock`, `WallClock`); `Secret`; and an optional or enum value carrying one directly (`Directory?`, `Result<TcpStream, E>`, `Secret?`); the linear runtime objects `Credit`, `Link` and `Reply` ("actor links and messages", below), and `Budget` when it exists |
| NotSendable | refused | `Grant<P>`; function values (a closure can capture references); lockable and linear structs; `opaque` structs (their module may rely on there being one value: a DRBG state, a key's use count, a key it zeroises); `sensitive` structs (their access rules do not yet extend to another actor); structs with a `private` field (an invariant of their module); every struct declared in Seachest; a struct or enum with a modifier this table does not name; a Move type reached through a struct, `List` or `Map` (another name for the container would keep the authority or the secret: a struct with a `Secret` field is NotSendable); any type containing one of these; any type this table does not name |

- **Strings (D24).** The type `string` is Copy: a string computed at run time lives in the heap of
  the actor that made it, and a type cannot say whether a value was computed. A string literal is
  static data, so the literal expression is Static (`sendable_expr`); once stored in a variable,
  field or collection it is just a `string`. A sender may therefore pass a literal without a copy,
  and the copier (P3) may skip a string it finds in static data, but no rule relies on the
  difference.
- **Static values are never pointers into a sender's heap.** Today `int?` and every enum value are
  allocated on the heap; P3 rebuilds such a value in the receiver (its tag or its integer) unless
  it lives in static data, and P2 moves string literals' storage out of every actor heap.
- **Sending a host handle or a `Secret` (CWE-567, CWE-672).** They are not linear: a program may keep
  one as long as it likes and under several names. So a message, a spawn or an answer may carry one
  only where the compiler can see every name it has, within one function (`check_giving` in
  `compiler/checker.cap`):
  1. **Where it comes from.** It came straight from the built-in that issues it (`secret_env`,
     `host_temp_directory`, `host_tcp` and the other `host_` functions), or in the message being
     handled. One read from a field, a collection or a function's own parameter cannot be sent.
  2. **Its names.** `T b = a;` and `if (let b = a)` give it another name. All its names are one value.
  3. **Lending.** Passing it to a built-in function, or to a function that itself only lends it,
     keeps no name for it.
  4. **Keeping.** Storing it in a field, a struct, an enum other than an optional, or a collection,
     capturing it in a closure, returning it, assigning it to an existing variable, or passing it to a
     function that may do one of these may leave a name that the compiler cannot follow. Then it
     cannot be sent (CWE-567).
  5. **After a send** none of its names may be used on any path, nor may it be sent twice (CWE-672).
     A send on one branch counts after the branches join, and a send in a loop counts on the next turn.
     The one exception is the `Refused` case of the `match` on that send, where the sender still has it.
  6. **Handles that need another** cannot be sent, nor can `NetBytes`: a `TcpStream`, `UdpChannel`, `SharedMemory` or
     `NetDeadline` works only with the authority or clock it was made from, and a `Directory` from
     `dir_sub` does not come from an issuer. The authority itself can be sent.

  At run time the receiver gets the value, and what the sender had is wiped (a `Secret`, whose length
  becomes 0) or becomes a closed handle, so a second name would find nothing to use. A secret on its
  way lies in pages of its own, which are wiped before they are given back.

  A user's `linear struct` is not Move: it stands for a resource of the actor that holds it.
- **Secret.** A `Secret` is Move (decision 1 of 11 December 2026, revising D25, which had it
  copied into the receiver's secret pages). The sender gives it up, so only one copy of the key
  material exists. Like a host authority, a `Secret`
  reached through a struct, `List` or `Map` is NotSendable, because another name for the container
  would keep it; an optional or enum value carrying one directly (`Secret?`,
  `Result<Secret, E>`) is Move.
- **Opaque and module state.** An `opaque` struct, a struct with a `private` field and every
  Seachest struct are NotSendable, and so is anything that reaches one by any path (a field, a
  `List` or `Map` element, an optional, an enum payload, a generic instance's argument). There is
  no opt-out marker for a value-like opaque type; one would be a design decision.
- **Closures.** A function value is NotSendable, whatever its closures capture.

`capstanc check --sendable files...` checks the program and then prints, for every parameter and
declared local of every function and test, one line
`file:line: sendable name: type: Class (detail)`, with `; initialiser: Class (detail)` when the
initialiser's class differs from the type's (a string literal). Generic functions report one line
per instance. `tests/sendable/table.cap` lists every type kind with its expected class, and
`tests/sendable/seachest/probe.cap` Seachest's types.

## Concurrency: constants confined

**Status:** not yet stable. Part A5 of the concurrency plan
(`docs/proposals/CONCURRENCY-IMPLEMENTATION-PLAN.md`, decision D5 option (a), adopted by David on
10 December 2026). A constant is set once, before `main` runs, and any function may read it by
name, so under the actor model a constant whose value has identity is state shared by every
actor that reads it. The rule: **a constant that is not Static may be read only by sequential code
and by `actor Main`.** The checker computes what
the rule needs (`const_read_summaries` in `compiler/checker.cap`) and applies it to the constructor
and every behaviour of every actor other than `actor Main`; a breach is `error[CWE-567]`. Nothing changes at run time.
Stage 0 performs none of this.

- **Static constants.** A constant is Static when its type is Static in the sendable
  classification (`int`, `bool`, an enum without payloads, an optional of these), or when its
  initialiser is a string literal: its value is then the literal's static data, which is in no
  actor's heap (D24). Every other constant is *confined*: `string` computed at start-up, structs,
  enums with payloads, `List`, `Map`, function values and the rest. A constant's initialiser is
  not a read by an actor: it runs once, before `main`.
- **Static constants are read in place, so their storage is in no actor heap (P2).** Today an
  `int?`, every enum value and a string are heap objects, so a Static constant of such a type (an
  `int?`, a plain enum value, a string literal, an enum computed at start-up) is a pointer into the
  heap of the code that initialised it. When per-actor heaps exist, an actor reading one would
  hold a pointer into another heap; P2 must therefore place every Static constant's value outside
  any actor heap (in static data or an immutable area no collector frees), as it does for string
  literals.
- **What a function may read.** For every function and policy, the checker computes the confined
  constants that running it may read: by name in its own body, or through anything it may run, to
  a fixed point. What a body may run is what the constant-order rule follows: calls (methods,
  generic instances and interface methods are resolved to their function by then), the policy of
  a protected function, `authorize` and the test assertions, Seachest's function behind a hash
  builtin, and a closure where it is created. Counting a closure where it is created is sound
  because a function value is NotSendable and cannot be held by a Static constant: every closure
  an actor calls was created by code the actor itself runs.
- **Where the rule bites.** A9 checks the constructor and behaviours of each actor except
  `actor Main`; the message names the chain of calls that reaches the constant. The way out is to
  pass the value to the actor in a message or at spawn (it is copied, D1), or to make the
  constant Static.

`capstanc check --const-reads files...` checks the program and then prints one line
`file:line: const-reads constant NAME: type: Static|confined` for every constant, and one line
`file:line: const-reads f() reads A, B` for every function and policy that may read a confined
constant (a closure is shown as `a closure`, an instance with its type arguments).
`tests/confined/table.cap` covers each way a read can be reached.
`capstanc check --const-reads-as-actor FUNCTION files...` applies the rule, through
`check_confined_constants`, to one function as if it were the behaviour of an actor other than
`actor Main`, so the rule and its message are tested before actors exist. Only one query flag is
accepted at a time.

## Concurrency: actor declarations

**Status:** not yet stable. Part A9 of the concurrency plan; the rules are those of section 2 of
[CONCURRENCY-ACTORS-V1.md](architecture/CONCURRENCY-ACTORS-V1.md). The C backend builds a program with
actors, and its runtime runs them on several threads (parts P4 to P6). `capstanc native` builds one too, with
the same runtime behaviour (parts N3 and N4), but not for the Helm kernel, and stage 0 refuses actors (D11).

```capstan
actor struct Counter {
    int total;
    new(int start) { self.total = start; }
    behaviour add(int n) { self.bump(n); }
    int bump(int n) { self.total += n; return self.total; }
}
```

- **Form.** `actor struct Name { ... }` holds fields, one constructor `new(...)`, behaviours
  `behaviour name(...)` and methods. A constructor and a behaviour have no result. An actor has no
  type parameters, and no part of it is marked `private`, because all of it is. `actor` and
  `behaviour` are not reserved words.
- **No reference to an actor (CWE-567).** No type in the program may name an actor: not a variable,
  field, payload, parameter, result, type argument or function type. `new Counter{...}` is refused.
  Inside the actor, `self` may be used only to reach a field or call a method; it cannot be
  returned, passed, compared, stored or captured by a closure. So an actor's fields are reached only
  by its own code.
- **Behaviours are not called (CWE-567).** Neither a behaviour nor the constructor can be called,
  from inside the actor either. A behaviour never runs inside another.
- **Parameters are sendable (CWE-567).** Every parameter of a constructor or behaviour is Static,
  Copy or Move ("sendable classification", above).
- **Nothing waits (CWE-833), and constants are confined (CWE-567).** The rules of "the blocks effect"
  and "constants confined", above, apply to every constructor and behaviour, with their exceptions
  for actor Main.
- **Fields are set first (CWE-457).** The constructor sets every field with an assignment that is a
  statement directly in its body. Before that assignment nothing may read the field, and before the
  last of them the constructor may not call a method or return. An assignment inside an `if` or a
  loop does not count.
- **Linear fields (CWE-772).** A field may hold a linear value, for example a `Link`. The actor's own
  code may move it out, and must put a value back before the behaviour or method ends and before it
  calls another method of the actor, on every path, unless the actor stops.
- **Limits.** `actor struct Counter limits { mailbox: 8, heap: 1 << 20 } { ... }` says what one such
  actor may use. A limit not named has its default, and `limits` is not a reserved word. A value is
  written with digits, `*` and `<<`.

  | Limit | Meaning | Default | Range |
  |---|---|---|---|
  | `mailbox` | messages that can wait for it | 64 | 1 to 65,536 |
  | `replies` | requests it may have unanswered | 16 | 0 to 65,536 |
  | `io` | I/O requests and timers it may have pending | 16 | 0 to 65,536 |
  | `heap` | bytes of memory | 16 MiB | 64 KiB to 1 TiB |
  | `steps` | work one handler may do | 100,000,000 | 1 to 2^62 |
- **Actor Main.** `actor struct Main` is where an actor program starts, and the program starts it once.
  Its constructor takes the program's `Budget`, or nothing. A program cannot have both actor Main and
  `main()`, and an imported module can declare neither (CWE-250).

`tests/actors/` holds one program for each rule.

## Concurrency: actor links and messages

**Status:** not yet stable, as above. Part A10 of the concurrency plan; the
rules are those of sections 3 to 6 of
[CONCURRENCY-ACTORS-V1.md](architecture/CONCURRENCY-ACTORS-V1.md). These names exist only in a program
that declares an actor, which may then declare none of them itself (CWE-694).

```capstan
actor struct Asker {
    Link<Counter> out;
    int seen;
    new(Link<Counter> counter) { self.out = counter; self.seen = 0; }
    behaviour ask() {
        if (let c = self.out.credit()) {
            match (c.report(reply_to(got))) {
                case Sent { }
                case Refused(credit, kept, _why) { credit.give_back(); kept.release(); }
            }
        }
    }
    behaviour got(Answer<int> a) {
        match (a) { case Value(n) { self.seen = n; } case Refused(_why) { } }
    }
}
```

- **Linear values.** `Link<A>`, `Credit<A>` and `Reply<T>` are linear structs that no program can
  create or destroy: each is used up exactly once on every path (CWE-772, CWE-1341, CWE-672).
  `A` must be an actor, and `T` must be sendable.
- **`Link<A>`:** `credit()` gives `Credit<A>?`; `split(int credits)` gives `Link<A>?`; `notify()` asks
  for one `credit_returned` message once the link has a credit; `release()` uses the link up.
  `notify()` is written only inside an actor that declares `behaviour credit_returned()`. It gives
  `NotifyOutcome.Asked`, or `HopsSpent` when nothing was asked, and may not be ignored (CWE-252).
- **Sending.** `Credit<A>` has one method for each behaviour of `A`, with the behaviour's parameters. It
  uses the credit up and gives an outcome that must be matched: `Sent`, or
  `Refused(credit, kept, why)`. So nothing can be sent without a credit, and no refusal can be
  ignored. `give_back()` returns an unused credit.
- **`kept`** has a field for each argument that holds a linear value, with the parameter's name. When
  it has any it is itself linear: move each field out and `destroy(kept)`, or call `kept.release()`,
  which releases links, gives back credits and refuses replies. A `Reply<T>` is kept as `Reply<T>?`.
- **`why`** is a `SendRefusal`: `NoReplySlot`, `Stopped`, `HopsSpent`, `MessageTooLarge` or
  `ReceiverHeapFull`.
- **Replies.** `Reply<T>` has `answer(T value)` and `refuse()`. `reply_to(b)` makes one. It is written only
  as an argument of a send, and `b` is a behaviour of the same actor whose one parameter is an
  `Answer<T>`: `Value(T value)` or `Refused(AnswerRefusal why)`, where `why` is `Declined`, `Stopped`
  or `ReceiverHeapFull`.
- **`stop()`** ends the behaviour and the actor. It is written only in a behaviour, where no linear
  value may still be in the actor's fields or in hand (CWE-772).
- **Host handles and secrets (CWE-567, CWE-672).** A message, a spawn or an answer may carry one when
  the compiler can see every name the sender has for it, and none is used afterwards: see "sendable
  classification". An actor that ends closes the handles and wipes the secrets that its fields hold
  directly or in an optional.
- **Untrusted data.** The checks that follow data between functions follow it through a message to
  the behaviour that handles it, through an answer, and through a spawn to the constructor.

## Concurrency: budgets, spawning and actor Main

**Status:** not yet stable, as above. Parts A8 and A11 of the concurrency plan;
the rules are those of sections 6 to 8 of
[CONCURRENCY-ACTORS-V1.md](architecture/CONCURRENCY-ACTORS-V1.md).

```capstan
actor struct Main {
    new(Budget budget) {
        println("starting");
        if (let one = budget.take_for(Counter)) {
            match (spawn Counter(0) with one) {
                case Spawned(link) { link.release(); }
                case Refused(back, _kept, _why) { back.give_back(); set_exit_status(1); }
            }
        }
        budget.give_back();
    }
}
```

- **`Budget`** is a linear value (CWE-772, CWE-1341), the right to create so many actors with so much
  heap and so many mailbox slots. Only the program makes one, for actor Main.
  `take(int actors, int heap, int slots)` gives `Budget?`, a part of it, or `none` when it holds too
  little. `take_for(A)` takes what one actor `A` asks for in its limits. `give_back()` uses it up. A
  budget may be kept in a field, passed to a function or sent to another actor.
- **`spawn A(args) with budget`** is the only way to create an actor (CWE-770). It uses the budget up
  and gives an outcome that must be matched: `Spawned(link)` with the actor's only `Link<A>`, or
  `Refused(budget, kept, why)`, where nothing was created, `kept` is as for a send and `why` is a
  `SpawnRefusal`: `HopsSpent`, `BudgetTooSmall` or `ArgumentsTooLarge`. The new actor has all the heap
  and mailbox slots of that budget, whatever its declared limits. `spawn` and `with` are not
  reserved words. Actor Main cannot be spawned (CWE-250).
- **Waiting (CWE-833).** Actor Main's constructor may wait until its first spawn. After a call that may
  spawn, on any path, and in the functions it calls, no call may wait.
- **Only at the start (CWE-250).** The calls that issue host authority, listed under "Built-in functions" as
  callable only in `main` or a test, may also be made in actor Main's constructor, written there and not
  in a function it calls. No other actor code may make them. `exit()` counts as waiting, so no
  behaviour and no other constructor can reach it, nor can actor Main's constructor after its first spawn.
- **`set_exit_status(int)`** sets the status, 0 to 255, that the program ends with (CWE-681). Only actor
  Main's code may call it.
- **Asking the outside.** An actor may not wait, so it asks and gets the answer in a behaviour of its
  own. Every call returns a `StartOutcome` that may not be ignored (CWE-252): `Started`, or why nothing
  was started, `NoReplySlot`, `NoIoSlot`, `OutOfRange`, `ClockFailed` or `NoRoom`. What is in progress uses one of
  the actor's reply slots and one of its I/O slots (CWE-770). It keeps the actor from being
  unreachable, and its answer never comes once the actor has stopped. This wording is provisional.
  - `start_timer(clock, ms, reply_to(b))`: about `ms` milliseconds later, and never sooner, `b(Answer<int>)`
    gets `Value(now)`, the reading of the clock. The actor needs a `MonotonicClock` of its own, and `ms`
    is 1 to 366 days. Timers fire in the order they are due, and those due together in the order
    they were started.
  - `start_read_line(max, reply_to(b))`: `b(Answer<Tainted?>)` gets the next line of standard input that
    nobody asked for before, without its newline, or `none` at the end of input. As with
    `read_line(max)`, `max` is at most 1 MiB and a longer line stops the program (CWE-789). A line that
    the actor's heap has no room for is lost, and the answer is `Refused(ReceiverHeapFull)`.
  - Files: `start_` before `dir_read`, `dir_list`, `dir_create`, `dir_make`, `dir_remove`, `dir_remove_dir`,
    `dir_write` or a typed `dir_write_...`, with the arguments that one takes and then `reply_to(b)`. The
    arguments are checked as that one's are (CWE-20, CWE-22, CWE-434). For a read, `b(Answer<FileRead>)`
    gets `Value(Text(t))` or `Value(Failed(error))`; for a list, `b(Answer<FileNames>)` gets
    `Value(Names(l))` or `Value(Failed(error))`; for the others, `b(Answer<int>)` gets `Value` of what
    the call would return. A limit out of the call's range is `OutOfRange` instead of a stop. One actor's
    file operations are done one at a time, in the order it started them (CWE-362); those of different
    actors in any order. What is written is copied first, in room taken from the actor's heap: `NoRoom` if it
    has none. A file larger than the actor's heap is not read: `Refused(ReceiverHeapFull)`. What an actor
    started is still done if it stops, and before the program ends.
  - The network: `start_tcp_connect(s, deadline, reply_to(b))`, `start_tcp_send(s, data, deadline, reply_to(b))`,
    `start_tcp_receive(s, max, deadline, reply_to(b))`, `start_udp_send` and `start_udp_receive`.
    `tcp_open(authority)` makes the `TcpStream` to connect; it and `udp_open` send nothing and do not wait. To
    connect and to send, `b(Answer<int>)` gets 0 or an error, as `tcp_send` and `udp_send` give. On one stream
    all that sends is done in order and so is all that receives, neither waiting for the other; all wait for one
    that connects first. A receive reserves room for `max` bytes, `NoRoom` if the actor's heap has none.
    The deadline is as for the calls that wait, and an operation whose stream or authority is closed meanwhile
    is answered at once. `host_close` of a stream, a channel or their authorities does not wait. What an actor
    started ends with it, so to be sure that something is sent, it waits for the answer.
  - A receive is answered with `Answer<NetBytes>`. Only the network library can look into `NetBytes`
    (`net_bytes(b)`, CWE-20), and it cannot be sent to another actor. A program gives it to
    `sealed_arrived()` (`lib/net/sealed_actor.cap`), which gives back an authenticated message, or says that the
    datagram was dropped. `sealed_seal()` makes the datagram to send.
- **Running.** The handlers of an actor run one at a time, each to its end. The program ends when no message is left and nothing asked of the outside is in
  progress. A trap
  in any actor stops all of them. So does a handler that runs for more steps than its actor's `steps`
  (CWE-834), an actor that needs more memory than its `heap` (CWE-400), and a program that would end
  with a request unanswered (CWE-833). That last rule is provisional.
- **For testing.** `CAPSTAN_SCHED_SEED=N` has the number N choose which actor runs next, and the same
  number gives the same run. Time then moves only when a timer fires, so `clock_now_ms()` shows that
  time and no run waits for a timer. A line that an actor asked for may come at any point, and the run
  waits for it there. What the network does no number can choose: it is answered when it comes, by the real
  clock. `CAPSTAN_SCHED_TRACE=1` prints each choice to standard error, and
  `CAPSTAN_SCHED_VERIFY=1` checks the runtime's own accounts after every message.
- **Workers.** Without a seed, as many threads run actors as the machine has cores, or as
  `CAPSTAN_WORKERS=N` says (at most 64). An actor is never run by two at a time. Nothing is promised about
  the order in which different actors run.
- **`std/actors`** (`import std "actors";`, not yet stable) holds what such programs write again and again.
  `Pool<A>` holds links to workers of one kind: `pool_next(p)` gives `Ready(p, credit)` for one that has
  room, each in turn, or `Busy(p)`. `pool_share(p, n)` parts `n` credits of a worker for another actor, and
  `pool_take(p)` takes a worker out, which is also how an actor asks to be told when there is room. `Gather<T>`
  counts the requests that are still open and keeps their answers. For a program with one thread and no
  actors there is `lib/watch/watch.cap`, whose event loop runs its handlers one at a time.

## Statements

`T name = expr;`, `target = expr;`, `target += expr;`, `target -= expr;`, `if (cond) {...} else {...}`,
`if (let x = opt) {...} else {...}`, `while (cond) {...}`, `for (init; cond; step) {...}`,
`return expr;`, `break;`, `continue;`, and expression statements (calls only).
Braces are required around every body.

**Ignored results (CWE-252).** A call whose value has a type that is or contains an enum
(`Result<T, E>` or any other instance of a generic enum included; a `data enum` only through
its variants' fields, as above) or an optional one (`Saved?`,
`Result<int, E>?`: a `?` in a signature does not switch the rule off) says how the call went:
its value is an *obligation*, and nothing may drop it unread (decision 5 of 11 December 2026).
"Contains" is through list or map elements and struct fields, so `List<Result<int, E>>` and a
struct with a `Saved` field are obligation types too (linear payloads and function values are
excepted, as below). The calls are those of the
program's functions and methods and of function values; what a built-in collection method
returns (`xs.pop()`, `m.get(k)`) is an element, not an outcome, and is not this rule's. Each of
these is an error in every build, with or without `--strict` or `--release`, in functions,
methods, closures, policies and tests alike:

- a call statement, `f();`, `s.add(x);`, a call of a function value, or the call in
  parentheses (`(f());`), including a `for` statement's clauses;
- `e?;` when the value `?` takes out of `Ok` is itself an enum (`Result<SetAdd, E>`): the `Err`
  would propagate and the `SetAdd` would be dropped;
- a `match` with no `case`, only an `else`, whatever its subject: it runs whatever the value is;
- a store of an obligation into a name (a local, a parameter, an `if (let ...)` or `case`
  binding), whatever the name (unlike the unused-variable warning, CWE-563, `_` does not exempt
  it), unless, from the store, the name is read **on every path** before the value is lost:
  before the name is given another value, its scope ends, the function returns (a `?` that
  returns its `Err` included), or a `break` or `continue` leaves its scope behind. Dropping it on
  any path is a discard, and replacing it is dropping it: `Saved r = save(1); if (c) { return
  1; } print(r);`, `r = save(1); r = save(2);` and a default that one branch replaces
  (`Saved r = save(n); if (c) { r = save(0); } print(r);`) are all refused. Choose, then call
  (`int k = n; if (c) { k = 0; } Saved r = save(k);`), or read the first value before replacing
  it. A retry loop that reads its result at the top of each round and leaves only after reading
  it is accepted.

*Reading* is any use as a value: a comparison, an argument (passing it to a function the
program wrote counts, as a use that is visible in the source and deliberate), a return, a
match subject, an interpolation, a field of a new value. Assigning to a name is not reading it.
Two exceptions:
- **A parameter passed on.** A parameter (or a closure's capture) that holds an obligation the
  function stored in it is not read by passing it on to another function, nor by passing on a
  name that may share its object (`List<Saved> q = p; ignore(q);`, an optional copy, or what
  `if (let ...)` unwraps from one), a new value holding it
  (`ignore(new Bag{xs: p})`) or a closure that captured it. Only iterating over it, reading its
  fields or returning it reads it.
- **A result passed with a container.** A call given an obligation, or a value holding one,
  together with another argument that can take it (`store(xs, save(1))`, `set_saved(b, r)`) may
  store it there. So the obligation goes to that argument, which the caller must then read whole
  (`store(xs, save(1)); count(xs);`); the caller does not look into the callee. The same holds
  for a closure created with both captured.
  - *Can take*: the argument's type can hold, at any depth, an obligation type that the first
    argument's type can hold at any depth (through lists, maps, optionals, struct fields and
    enum payloads, a `data enum`'s included). So a helper that stores only a part of its
    argument (`q.push(b.s)`, a payload a `match` takes out, `b.s = ys[0]`), or wraps it, is
    covered. A struct can take it in any field; any other type only in a list or map inside it.
    The program is complete, so a function value counts as holding what any closure of its type
    captures: it can take a result in the lists and maps those closures capture.
  - *Which variable*: an argument written as a path from a variable (`xs`, `b.items`, an
    optional list `o`) gives it to that variable. A function value written as a path (a closure
    called, `put(save(1))`, or passed) gives it to that variable and every variable that shares
    an object with it (what its closure captured, and what was given to a call that made it,
    `storer(xs)`); a parameter so given it must be read after. Only a local given nothing but
    closures written in the function, none of which captured such an object, is given nothing.
    A closure written in the call gives it to its captures. Any other argument
    (`store(same(xs), r)`, `store(copy_of(xs), r)`, `store(fresh(), r)`) may be a new value or a
    copy, so the call is refused: bind the value to a name.
  - *One argument alone*: a value with a list or map inside it that can take an obligation held
    in another field of the same struct or variant (`struct Bag { Saved s; List<Saved> xs; }`,
    or a list of them) may have it moved within (`p.xs.push(p.s)`), so
    passing it does not read it: it is given back to its variable, which is then read field by
    field (each element of a list of such values whole, in one of the canonical iterations). A
    list of obligations alone is read by passing it on.
  - Such a call must be a statement of its own. In a condition, a `match` subject or a returned
    value, it is refused.
  - A helper that only logs its arguments is a false positive of this rule; read the container
    after the call.
*Obligations move*: copying a name that may hold one (`Saved b = r;`, `b = r;`, `r = r;`),
wrapping it or a call's result in a new value (a struct value, an enum value, `Result.Ok(r)`,
a closure that captures it, or what a call given such a closure returns when that can hold a
closure), or unwrapping it (`if (let x = r)`; `match (r) { case Ok(v) ... }` for each binding
whose type is an enum or an optional one, when the subject is a result or a name that may hold
one) moves the obligation to the name that receives the value, which must then meet the same
rule; a closure that carries one is read by calling it or passing it on.

**Containers.** Storing an obligation into an object (`b.s = save(1)`, `xs[i] = save(1)`, or the
built-in methods `push`, `set`, `insert` and `append`) gives it to the local at the root of the
object (`b`, `xs`, `m`, and `w` for `w.xs.push(v)`). That holds for a parameter's object too, under a
boundary contract: callers are responsible for the obligations they create, and callees for the
ones they create. An obligation that originates in a call made in the function, directly or
through locals, copies, wrappers or takes (`p.push(save(1))`, `Saved s = save(1); p.push(s);`,
`b.s = s`), must be read in the function before it is stored into a parameter's object, or the
parameter read after it on every path (returned, for example). An obligation that entered from
outside (a parameter's value, or a closure's capture) is the caller's, so a helper may store it
into a parameter's object (`void put(Box b, Saved s) { b.s = s; }`). A call's value is a new
obligation of the function that made the call, even when the callee returns its argument
(`p.push(id(s))` is refused where `p.push(new Box{s: s})` is not). A list or map that holds an
obligation is read only **whole**: passed as an argument, returned, or stored or copied into
something (which moves it, as above). Reading one element (`xs[0]`) does not read it, since one
element read cannot stand for the others; nor does calling a built-in method on it, on any path
from its root (`xs.len()`, `w.xs.len()`, `m.has(k)`, `m.keys()`, `xs.clear()`, `xs.sort()`, and
the adding and removing methods). Taking an element out (`xs[i]`, `xs.pop()`, `xs.remove_at(i)`,
`m.get(k)`) is a move, as `b = r` is: what is taken is an obligation of its own, and the
container still holds the rest. A struct local or parameter is followed **field by field**: each
field whose type is an obligation type is held on its own (a struct field by its own such
fields), and the struct is read on a path when every one of them is read there, or when it is
used whole. Reading an enum or optional field (`desc(rp.s)`) reads it, and moves its result as a
taken element does; a list or map field is read when used whole (`count(b.got)`); a field of
another type (`b.n`) reads nothing. So `Report rp = report(1); println(desc(rp.s));` is accepted
when `s` is its only result field, and reading one of two result fields is refused. Four loops
read a container whole, but only on the path where the loop ends because its condition is false,
having taken every element. A `break`, `return` or `?` that leaves the loop early leaves the
container unread on that path, so what it still holds must be read there some other way (passed
on or returned); returning at the first failure and dropping the rest is a discard. The loops
are:

- `for (int i = 0; i < xs.len(); i += 1) { ... }`, whose body reads `xs[i]` on every path
  before any `break`, `continue` or `return`, and changes neither `xs` (no `push`, `pop`, `set`,
  `insert`, `append`, `clear`, `remove`, `remove_at`, `sort` or assignment) nor `i`;
- `List<K> ks = m.keys(); for (int i = 0; i < ks.len(); i += 1) { ... }`, with `ks` declared
  once and never changed, whose body reads `m.get(ks[i])` on every path in the same way and
  changes neither `m` nor `ks`;
- `while (q.len() > 0) { ... }`, whose body pops (`q.pop()`) on every path in the same way and
  changes `q` in no other way;
- `for (int i = 0; i < w.xs.len(); i += 1) { ... }` over a list in a field of a local, whose
  body reads `w.xs[i]` on every path in the same way and changes neither `i` nor the list
  `w.xs` (no assignment to it, to `w` or into it, and no mutator on it); other fields of `w` may
  change (`w.n += 1`).

No other loop reads a container: not a counting `while` (`while (i < xs.len()) { ... i += 1; }`),
nor a take inside an inner loop of the body, which may run no times, nor direct nested indexing
(`ll[i][j]` in an inner loop). Copy the element to a local in a canonical body (`List<T> inner =
ll[i];`), or pass the container whole to a function.

**Dropping elements.** On a list or map that may hold an unread obligation, an operation that
can drop an element drops the obligation it holds. So it is refused unless the element was taken
first, and what was taken is then read by the usual rule. The operations are:

- `xs.pop();` and `xs.remove_at(i);` as statements (take with `if (let x = xs.pop()) { ... }` or
  `T x = xs.remove_at(i);`);
- `m.remove(k)` anywhere (it yields only a `bool`);
- `xs.clear()`, `xs[i] = v` and `m.set(k, v)`.

Taken first means one of these, with the same index or key written the same way:

- a declaration earlier in the same block takes the element (`Saved old = xs[i];`,
  `Saved? old = m.get(k);`);
- an `if (let old = m.get(k)) { ... }` statement earlier in the same block takes it;
- the operation is inside `if (let old = m.get(k)) { ... }`;
- for `m.set(k, v)`, the operation is inside `if (!m.has(k)) { ... }`, where nothing is replaced.

In every case nothing between the take (or guard) and the operation may change the container
through any name that shares it, pass it to a function, or assign a name the key uses. The
operation must be the first change there, and not inside a loop the take or guard is outside.

The language has no map insertion that refuses to overwrite. Apart from those forms, `m.set(K, v)`
is accepted when:

- `m` is a local made with `new Map<T>()`, never assigned, shared or passed to a function before
  the set;
- every key ever stored in it is a distinct constant (a literal or a named constant);
- no set of it is in a loop.

Computed keys need a guard. `xs.sort()` drops nothing. A container that holds nothing unread
(before its first result, or after a canonical iteration) may be changed freely.

**Shared objects, parameters and closures.**
- **Shared objects.** Names that share a list, map or struct (`ys = xs`, `List<T> ys = b.xs`,
  `b.xs = xs`, `new Bag{xs: xs}`, `outer.push(xs)`) all hold what is stored into it. A result
  stored through one is given to every name sharing the object by then (in a loop, to every name
  that ever shares it), for both the whole-use rule and the drop rule.
- **Parameters and closures.** A parameter whose type can hold an obligation counts as holding one
  for the drop rule only. So a helper that clears, pops or overwrites a caller's results without
  reading them is refused. A closure is a function of its captures, so the same holds for a
  captured container. Passing a container whole to a helper stays a visible use otherwise.

What each iteration takes out is a value of its own, which must be read on every path through
the body, before it ends or a `break`, `continue` or `return` leaves it, by the usual rule: an
enum element wherever it is evaluated; a list or map element when used whole; a struct element
when each of its result fields is read (`bs[i].s` and `bs[i].t`) or when it is used whole (for
example given to a local, `Box b = bs[i];`, which then holds it). Reading another field
(`bs[i].n`) or calling a method that reads no element (`ll[i].len()`) on it reads nothing, and
then the loop does not read the container. A field or
element given a result and replaced by the next statement that touches it, with nothing in
between that calls or reads the object, is reported as that.

The checker decides this with two analyses over each body, after `?` has been rewritten into a
`match` whose `Err` case returns and closures into values: forward, which names may hold an
unread obligation (so which stores carry one, including moves); backward, which names are read
on every path before they are lost (to a fixed point for loops; a loop that does not settle
refuses the body rather than guess). There is deliberately no form that says "ignore this".
A function value is lowered to an enum but is not one in the language, so dropping a returned
closure is not this rule's. An enum that carries a linear value is refused by the linear rule
(CWE-772) wherever it is dropped, which says what is lost more exactly. In a generic body
refused for one instantiation, the error also names the call that made that instance; in a
generic body checked for every type argument, it says so.

Stage 0 (`bootstrap/capstan0.py`), which has no types, refuses the statements: a call
statement whose function's declarations (or the declarations of every method of that name)
return an enum or an optional one, and a `match` with no case. A method whose name is also a
built-in method's (`pop`, `get`) may be the built-in, so stage 0 accepts those statements and
leaves them to the checker. Where the declarations cannot tell (methods whose declarations
disagree, a generic result, a call of a function value, the value of `e?;`), the statement keeps
a check that stops the program with CWE-252 if the value is an enum's. Stage 0 does not run the
analysis of results held in names: it accepts those programs, and leaves them to the checker.
So stage 0 never refuses or stops a program the checker accepts. The `int` results of
`dir_write()` and the other host operations listed under "Warnings" are a separate rule, a
warning.

## Expressions

Precedence from low to high: `||`, `&&`, `== !=`, `< <= > >=`, `+ -`, `* / %`, unary `! - ~`,
then postfix `.field`, `.method(args)`, `[index]`.

Integer arithmetic uses signed 64-bit two's-complement values. Addition,
subtraction, multiplication and unary negation are checked; an unrepresentable
result stops the program. The identifier reported follows the operator, the same
in the C backend, the native backend and stage 0: CWE-191 for binary `-` (and
`-=`, `--`), whichever way the result is out of range, and CWE-190 for `+`, `*`,
unary `-`, `/` and `<<`. Division truncates toward zero.
Remainder is defined by `a = q*b + r`, where `q` is that truncating quotient;
a nonzero remainder has the sign of the dividend and `|r| < |b|`.
Division or remainder by zero stops the program with CWE-369.
Let `MIN = -2^63`. `MIN / -1` stops with CWE-190, while
`0x8000000000000000 % -1` returns `0`: the remainder is representable even
though the corresponding quotient is not. Implementations must special-case
this remainder pair before any host operation that could overflow or be
undefined. The sign is a unary operator, not part of a decimal token; use the
hexadecimal literal `0x8000000000000000` or an in-range arithmetic expression
to denote the minimum signed integer.
Negating the minimum, `-0x8000000000000000`, stops with CWE-190 where it is
evaluated, in a constant's initialiser as anywhere else (when the constant is
initialised): the compiler never evaluates it itself.

Bitwise operators `&`, `|`, `^` and shifts `<<`, `>>`, `>>>` **may not be combined with any other
operator without parentheses** (CWE-783): `(x & 1) == 0`, never `x & 1 == 0`, which C reads as
`x & (1 == 0)`. A chain of one of `&`, `|`, `^` needs none (`a | b | c`); shifts are always grouped
explicitly. Their meaning therefore never depends on precedence.

- `&`, `|`, `^` and `~` work on `int` as 64-bit two's complement. On `bool` they are an error
  (CWE-480): use `&&`, `||`, `!=` and `!`.
- `a << n` requires `0 <= n <= 63` (CWE-1335) and is checked like multiplication: if a bit would
  be lost, the program stops (CWE-190). `a >> n` shifts right keeping the sign; `a >>> n` shifts
  right filling with zeros. Both require `0 <= n <= 63`. A literal count outside 0..63 is a
  compile error; a computed one stops the program.
- `wrapping_add(a, b)`, `wrapping_sub(a, b)`, `wrapping_mul(a, b)` and `wrapping_shl(a, n)` compute
  modulo 2^64, for hashing and cryptography. Ordinary `+`, `-`, `*` and `<<` stay checked.
- `>>` and `>>>` are written as adjacent `>` characters, so `Map<List<int>>` still closes two
  type arguments.

- `$"Hello {name}, {count} new"` is an interpolated string: it means `"Hello " + to_text(name) + ", " + to_text(count) + " new"`,
  so every rule for `+` applies (interpolating `Tainted` yields `Tainted`, interpolating into `Html` stays `Html`, a `Secret`
  cannot be interpolated). `int` and `bool` are converted to text; `{{` and `}}` are literal braces.
  Each hole holds exactly one expression, parsed on its own: what is written in a hole cannot
  close, continue or add to the expression around it (`$"{1) + to_text(2}"` and `$"{a, b}"` are
  syntax errors), and an empty hole is an error. The same holds for the holes of an `html"..."`
  literal. The conversion of a hole is the builtin `to_text` itself: nothing a program declares
  can stand in for it.
- `+` adds `int`s or concatenates strings. If either string operand is `Tainted`, the result is `Tainted`. A text type (`Html`, `LogText`, `CsvText`, `CSource`, `Arg`) joined with fixed text or with its own type keeps its type; a computed `string` joined to it follows the rule under "Text types" (encoded for `LogText`, refused for the others); mixed text types and unescaped `Tainted` concatenation are rejected (CWE-116). `+=` is the same join. For `CSource` and `CChunk` every join must also show a separator where its two sides meet (see the `CSource` row); the result of `+` is `CSource`.
- **Text types** (section 3.2 of [SINK-TYPES-V0.1.md](proposals/SINK-TYPES-V0.1.md)). `Html`, `LogText`, `CsvText` and `CSource` are text that is safe in one output grammar, and one rule covers them. A value of a text type `T` is made in two ways only: from **fixed text**, and by `T`'s encoder (`escape_html()`, `escape_log()`, `escape_csv()`; for `CSource`, the constructors `c_ident()`, `c_digits()` and `c_string()`). So wherever a `string` meets `T`, by `+` or `+=`, in an interpolation, or as a whole value (an initialiser, a `return`, an assignment, a field, a list element, a map value, an enum value, an optional, an argument, a closure's parameter or result, a type argument, a constant), the string must be fixed text. Fixed text is a string literal, a `const` whose value is fixed text, a constant parameter of the enclosing function, `int_to_str()` or an interpolated `int` or `bool`, and a join of those; it is taken as written. It is a property of the expression, not of the value: a local that holds a literal is computed text. Computed text is refused with CWE-116, and the diagnostic names the encoder, except for `LogText`, where the compiler applies `escape_log()` itself, because escaping for a terminal does not change what the text means, while quoting a CSV field or escaping markup does. `Html` narrows fixed text to literals and requires complete markup (see its row). `CSource` has no number hole: `int_to_str()` and an interpolated `int` are computed text there, and a number enters through `c_digits()`; a constant parameter is not fixed text there either, because the compiler reads the fixed text of C source to see how it begins and ends. `Arg`, one argument of `run()`, follows the same rule with a validator in place of an encoder and one rule more for numbers (see its row). The digits of a `ByteInt` are `LogText`, not fixed text, for every text type. A text type never converts to `string` or to another text type.
- **Fixed text of C source** (`CSource`, `CChunk`; [CSOURCE-V0.2.md](proposals/CSOURCE-V0.2.md), section 8; `c_lex` in `compiler/checker.cap`; an independently written model in `tests/unit/csource_tokens.py`). Fixed text is a sequence of whole tokens from this set, with blanks between them where it likes, and nothing else:

  | Token | What is accepted |
  |---|---|
  | identifier | ASCII letters, digits and `_`, and **one of three kinds** (David, 10 December 2026): a word of the C vocabulary (`c_vocab_rows()` in `compiler/checker.cap`, 237 words, exactly the words `compiler/codegen.cap` writes, which `tests/unit/csource_tokens.py` derives from it: the C11 keywords the emitter uses, `__auto_type`, `int64_t`, the runtime's types and the functions the emitter calls, `NULL`, `bool`, `true`, `false`, `INT64_C`, `INT64_MIN`, `stdout`, `fflush`, `main`, `CAP_LIT`, and the few names the emitted C declares, such as `argc`, `len` and `tag`); a name that begins with `cv_`; or a `CAPSTAN_` name of capitals, digits and underscores that is not one of the runtime's own, which it defines or tests (`CAPSTAN_RT_H`, `CAPSTAN_GC_H`, and the switch `CAPSTAN_NET_IPV4`, which `capstanc --net-ipv4` asks the C compiler for with `-DCAPSTAN_NET_IPV4=1` and C source may not define: "names 'CAPSTAN_RT_H', a macro of the C headers"). Any other name is refused ("names '...', which is not in the C vocabulary of CSource"), reported beside any other fault of the piece: `printf`, `system`, `assert`, `offsetof`, `_Pragma`, `__asm__`, `__builtin_expect`, a header's empty macro such as `__ARCH_WANT_RENAMEAT`. `tools/gen_c_macros.py --check` expands every macro of the vocabulary with each C compiler the host has (GCC and Clang; 24 configurations each: 6 standards, 4 sets of the build's flags; on Linux with glibc and on macOS) and refuses an expansion that is empty or holds `[`, `]`, `#`, a steering word or another reserved name (with named exceptions: `main`'s fixed `_Pragma`, `_Bool` for `bool`, `true` and `false`, `INT64_C`'s `##`, and on macOS `stdout`'s `__stdoutp`), or parentheses that do not close; it also refuses any name of the headers that begins with `cv_`. Not `import`, `module`, `export`, `__has_include`, `__has_include_next`, `__has_embed` either |
  | number | a preprocessing number: a digit, or `.` and a digit, then letters, digits, `_`, `.`, and a sign directly after `e`, `E`, `p` or `P` (`0x1e+5` is one number). No digit separator (`1'000`) |
  | string or character literal | `"..."` or `'...'` with no prefix or `L`, `u`, `U`, `u8`; closed on its line; not empty for `'`; nothing but a blank or a punctuator directly after it. No raw string |
  | punctuator | `[ ] ( ) { } . -> ++ -- & * + - ~ ! / % << >> < > <= >= == != ^ \| && \|\| ? : ; ... = *= /= %= += -= <<= >>= &= ^= \|= ,` |
  | blank | a space, a tab, a line feed, a whole `/* */` comment, a `//` comment with its line break |
  | directive | a line whose first token is `#`, whole with its line break in one piece: `#include <name>` or `#include "name"` of a listed header (the runtime's headers and the system headers they include; nothing else on the line); `#define CAPSTAN_NAME body` (object-like; the name is `CAPSTAN_` and capitals, digits, underscores, and not a macro of the headers such as the guard `CAPSTAN_RT_H`; the body is one number or one literal, so that the name stands for one token); `#undef CAPSTAN_NAME` with nothing after the name; `#error`; and `#line`, only as `"#line " + c_digits(n) + "\n"` or `"#line " + c_digits(n) + " " + c_string(file) + "\n"` in one expression |

  **Refused, each with its diagnostic** (all CWE-116, "this fixed text ..."; ordinary C among them is marked †):
  a byte outside ASCII, or a control byte other than a tab and a line feed ("holds a byte outside ASCII", "holds a control byte") †; `??` anywhere and a final `?` ("holds '??'", "ends with '?'") †; a backslash that ends a line or the piece, and any backslash, `$`, `@` or backquote in code ("holds a backslash at the end of a line", "holds the byte ... in code"); a digraph `<:` `:>` `<%` `%>` `%:` ("holds a digraph") †; `::`, `.*`, `->*`, `<=>`, one token in C++ and two in C ("holds '::', '.*', '->*' or '<=>'"); a digit separator, a raw string, any quote directly after a name that is not a prefix or after a number ("holds a quote directly after a letter or a digit", "holds a raw string literal") †; a letter, digit or quote directly after a literal, a literal suffix in C++ and adjacent literals in C ("holds a letter, a digit or a quote directly after a string or character literal") †; a literal or comment the piece does not finish ("ends inside a string or character literal", "holds '/*' with no '*/' after it", "holds '//' with no line break after it"), and a final `/`; `#` anywhere but at the start of a line ("holds '#' where no line begins") †; a directive without its line break in the piece ("begins a preprocessor directive and does not end its line"); `#pragma`, `#ident`, `#warning`, `#assert`, `#sccs`, a line marker, the null directive, and the conditionals `#if`, `#ifdef`, `#ifndef`, `#elif`, `#else`, `#endif`, which leave out lines the rules read as code ("holds the preprocessor directive '#...'") †, `#include_next`, `#import`, `#embed` ("holds #embed"), an `#include` of an unlisted header, of a macro, or with anything after the name †; a macro whose name is not `CAPSTAN_...` ("holds #define of 'x'") †, a function-like macro ("defines the function-like macro") †, a macro body with `#`, `##`, a tabled or a reserved name, with `[` or `]` ("defines a macro whose body holds '['"), or with parentheses it does not close or did not open ("defines a macro whose body opens a parenthesis it does not close", "... closes a parenthesis it did not open") †; a macro body that is not one number or one literal, an empty one included ("defines a macro whose body is not one number or one literal") †; `#define` or `#undef` of a macro the headers define ("which the C headers define") †; a token after the name in `#undef` ("holds a token after the name in #undef") †; a directive between a tabled or reserved name and the end of its parentheses ("holds a preprocessor directive after a macro") †; a comment that runs over the end of a directive's line; `[[`, also with directives' lines between the two, and `[` as the last code token of a piece ("holds '[['", "ends with '['": write `"[(" + index + ")]"`) †; a directive's tokens are not code to these rules, which look past its line; a tabled macro name (`assert`, `static_assert`, `offsetof`, the `va_` family, the `INTn_C` family, `asm`) or a name reserved for the implementation (`__x`, `_X`; not `__auto_type`, `_Bool`, `_Noreturn`, `__int128`, `__func__`) that ends its piece, or whose `(` does not close in the piece ("with parentheses that do not close in the same literal"), so that no constructor result and no other piece stands inside the parentheses of a macro that quotes or joins, of `asm`, `_Pragma`, `__attribute__`, `__declspec` or a builtin; after `asm`, `__asm__`, `_Pragma`, `__attribute__`, `__declspec` anything but `(` ("without '(' directly after it") †. The one result inside such parentheses is `"INT64_C(" + c_digits(n) + ")"` (any of the family, with `(-` too), in one expression.

  **The boundary rule.** Two pieces of fixed text side by side in an expression (through `+`, an interpolation, constants, empty pieces) are read again joined, and the join is refused unless the joined text is accepted as one piece and has exactly the tokens of the first followed by the tokens of the second ("C reads the end of the first and the start of the second as other tokens": `"as" + "m"`, `"%" + ":"`, `"/" + "*"`, `"0." + "'0"`, `"<" + "<="`, `".." + "."`, `"1e" + "+5"`, `"cap_" + "add"` †). Next to a constructor result fixed text shows a blank or a punctuator (not `.` beside `c_digits()`; a `+` or `-` that is the whole piece is refused as before). Next to a value the compiler cannot read, and across a piece that may be empty, it shows a blank or a closed punctuator, because the value may begin or end with any token: `x + "->f"`, `"*" + x`, `"!" + x` † are written `x + " ->f"`, `"*(" + x + ")"`. `+=`, `join()` and its separator follow the same rule with the left side taken at its type.
- **The compiler's privileged modules** (option A; [CSOURCE-V0.2.md](proposals/CSOURCE-V0.2.md), sections 11 and 12). Some operations are a privilege of the modules the compiler's build pins **by content**: a module has a privilege when the SHA-256 of its text is one the compiler's table pins for it, wherever the file is and however its path is spelt. `PRIV_CSOURCE` (`CSource` or `CChunk` in any declared type or any expression, so also `c_ident()`, `c_digits()`, `c_string()` and joins of C, and the writers `dir_write_c()` and `arg_write_c()`, even of a literal; CWE-94) belongs to the compiler's own modules (the Makefile's `SRC`). `file_bytes()` (CWE-434) belongs to them and to the formatter, the native drivers and Shroud's PNG encoder; `json_text()` (CWE-434) to them and to Shroud's accessibility encoder. The table (`build/privileged_table.cap`, written by `tools/privileged_table.py` for every build) is compiled into the compiler. In a file without the privilege each such use is refused, once per line, with "... is a privilege of the compiler's privileged modules (option A, ...): a module has it only when its text is one this compiler pins by SHA-256 for it, whatever its path, and this file's text is not". So `proj/compiler/evil.cap` is an ordinary program, and so is a copy of a compiler module with one byte changed. `capstanc-test --privileged-tests` (the test compiler only), for the compiler's own tests, gives every privilege to the files named on the command line and to nothing they import. `--release` refuses it (exit 2). No source text, import or environment variable sets it. Seachest's internals are pinned the same way: in a build passed `--seachest-tests` (which `--release` refuses, exit 2, except in `check`, which makes no program), only the compiler modules of the Makefile's `PRIV_SEACHEST_COMPILER` may call them, and only Seachest's tests of `PRIV_SEACHEST_TESTS` may call them, its test services, `seachest_clock_ns()`, `seachest_jitter_steps()` and `seachest_darwin()`; `--privileged-tests` gives its named files the compiler's role, never the tests'. A pinned module keeps a privilege only while every function, constant and type it reaches (after monomorphisation, through closure dispatch) is pinned compatibly or is Seachest (the closure rule); otherwise each use is refused, naming the unpinned declaration. `tcp_receive()` and `udp_receive()` belong only to the network library and its tests pinned by content (`PRIV_NET_RECEIVE`), never to a `lib/net/` path. Stage 0 has no checker and decides no privilege: it only builds the first compiler, which checks its own sources. **Option B (CSOURCE-V0.2 section 12): test authority exists only in the test toolchain.** `--privileged-tests` and `--seachest-tests` are options of the test compiler (`build/capstanc-test`, built by `make test-toolchain` with `compiler/authority_test.cap` and the test table) and of the test CLI `capstan-test`; the production compiler (`build/capstanc`, the native compiler), the CLI as `capstan`, the native drivers and the language server refuse them (exit 2), and the production language server refuses `privilegedTests`. The production table pins no Seachest test. The compiler's own Seachest role (`sc_sha256` in `native.cap`, `seachest_pin.cap`, `privileged_pin.cap`) is a production privilege, by pinned text, with no option.
- `==` and `!=` compare `int`, `bool` and strings. Structs and optionals cannot be compared.
- `/` truncates toward zero. Division by zero stops the program (CWE-369).
- **Evaluation is strictly left to right**, including function arguments.
  An assignment evaluates its target's receiver (`a` in `a.f = e`), or its list and then its
  index (`a[i] = e`), then the value, and then stores; an index out of range stops the program
  after the value has been evaluated.

### Methods

| Receiver | Methods |
|---|---|
| `string`, `Tainted` | `len()`, `at(i)` → byte as `int`, `slice(a, b)` → same type. On `Tainted` text, `len()` and `at(i)` give a `Tainted int` ([IMPLICIT-FLOW-V0.1.md](proposals/IMPLICIT-FLOW-V0.1.md) R2, decision 19), and `at` and `slice` are allowed only in an audited decoder (a file pinned by the SHA-256 of its text in `decoder_pins`, `compiler/seachest_pin.cap`) or in the compiler's own whole pinned program (R1, CWE-20); elsewhere input is decomposed by validators, regular expressions with a constant pattern and `lib/std/text`. A slice of trusted text at a labelled position is refused (decision 19) |
| `List<T>` | `len()`, `push(v)`, indexing `xs[i]`, `xs[i] = v`; created by `new List<T>()` (empty) or `new List<T>(n, v)` (`n` elements, each `v`). A labelled index (`Tainted int`) may select only numbers, Booleans or `Tainted` text, and what it selects is labelled; selecting trusted text, a struct, a list or an enum by input is refused, and a write, `insert` or `remove_at` at a labelled position needs a list of labelled values (decision 19, CWE-20). `len()` of a list of labelled or untrusted values is a `Tainted int`, and no list is created with a labelled size. The compiler's own whole pinned program is exempt from these rules (decision 16); nothing else is, by name, path or list (`tests/implicit_flow/exemptions.py`) |
| `Map<T>` | `get(k)` → `T?`, `set(k, v)`, `has(k)`, `keys()` → `List<string>` |

### Text that input chooses

The types above say which values come from input. A branch on one can still choose among the
program's own literals, and a loop that does so once for each part of the input would write the input
out again as fixed text. This is refused (CWE-20; [IMPLICIT-FLOW-V0.1.md](proposals/IMPLICIT-FLOW-V0.1.md)
R3 to R6 and decision 15): **where control repeats, a literal that the sink's encoder would have changed
is not written, returned, stored or joined into a text type under a choice that input made.**

- Control repeats in a loop, in a function called from one, in a recursive function, and in a function
  that more than one place calls (each of which may be called from two places in turn).
- Input made a choice when the condition was computed from input, at any distance: through validators,
  escapers, fields, collections, results and variables written under an earlier such choice. Which
  object is written, and which element is taken away, are choices too; and the answer of an operation on
  files, directories, the environment or the network counts as input.
- A literal the encoder leaves alone is allowed (`"unknown command"` in `LogText`): it reads the same
  either way. So is any literal outside repetition, where input chooses once at each place in the program's
  text: a branch, which literal; a number (how long the input is, or how far a loop got), which of the
  texts that the program computes from that number alone. That is no copy of the input: what it can say
  grows with the logarithm of the input's length, not with the input.
- The rule follows the value as well as the place. Fixed text held in a variable, field or element that
  input may have replaced in repeated code was picked by input, whichever literal it still holds, and is not joined or
  written by `print()`, `println()` or `stdout_write()` in repeated code. Text that a recursive function
  carries in a parameter and adds to under such a choice is refused as a loop's is. A separator chosen
  once, before the loop, is accepted.
- A plain `string` may be rebuilt this way. It gains nothing: no builtin that reaches outside takes a
  computed `string` as anything but data to encode.

- Input may choose **which whole outputs** are made, again and again: which lines `println()` writes
  (the line break it adds is not counted, so a program may copy input that it encodes line by line), which
  files are written, which commands run, and which status the program ends with. `Html` joins only complete
  markup, so input may choose which of the program's own elements and characters of element text appear,
  never a piece of a tag or an attribute.
- A loop that input ends, inside a repetition, is chosen whole: also what stands before the `break`, and
  what the loop leaves in a variable, field or element, even if every pass writes the same constant.
  All instances of one generic function count as that function. What a clock answers counts as input,
  because input can decide how long the program takes.
- In a program with actors, input can decide which message an actor handles next and how many there are, by
  what is sent and by how long that takes. So every behaviour, and every constructor but actor Main's, runs as
  repeated code that input chose, and what the runtime answers (whether a message was sent, a credit was there
  or a request was refused) counts as input.

The analysis covers the whole program. It is built to refuse more than it must rather than less; it is
tested, not proved. What to write instead: keep the text `Tainted` and escape it where it is used
(`escape_log(part)`), print whole lines with `println()`, one for each line of a longer message, and make
CSV records with `csv_row()` of `lib/std/csv.cap`.

### What is computed from input may only be compared

A digest without a key of something that input gave can be reversed by trying the likely inputs, and it can
be written by hand: a loop over the bytes, or arithmetic on a parsed number, is enough. So the rule does not
look for digests. **What arithmetic, the value of a byte or a digest makes of a value that input gave is
*derived*, and it may only be compared** (CWE-916; decision 14b, and R1 and R2 of
[CCAM-V02-M-AMENDMENT-1.md](proposals/CCAM-V02-M-AMENDMENT-1.md)).

- Input gave what a program reads: arguments, standard input, files, the environment, the network. What is
  validated, read as a number (`validate_int()`), escaped, sliced or joined is still that value or a part of it. It may be
  stored and sent as its type allows, and it is not derived.
- Derived are: the result of an arithmetic or bit operator, or of unary `-` or `~`, on such a number; the number
  that `at()` gives of such text or bytes; and `hash()`, `seachest_digest()`, `seachest_sha256()`,
  `seachest_hkdf()` and `seachest_kdf()` of such data. So is whatever is made of a derived value: text it is
  formatted into, a field, an element, a key of a map, a closure, another sum.
- A letter that `text_byte()` reads as a number and `taint_char()` writes again is that letter of the input, and not
  derived. A text may so be taken apart, kept as a list of bytes, and put together again, whole or in another order. The number
  itself is derived, and whatever else is done with it stays so: a sum with it, a digit of it, what stands at its place.
- What `seachest_aead_open()` or `seachest_frame_open()` gives is input. If the program seals a sum or a digest anywhere, everything that it opens is
  derived, since it may be that sum; so keep what is to be shown in decimal text, or as a `Count`, when it is sealed.
- What stands at a derived place, or under a derived key, is derived, whatever holds it: `"0123456789".slice(d, d + 1)`,
  `list[d]` and `map.get(k)` would write a digest out a digit at a time. So is what is left of a collection after
  something was written at, or taken from, such a place, and what is written through a record, a list or a map that
  was picked by one, as in `cells[d].n = 1`. A map that is keyed by a digest therefore answers `has()`,
  but what `get()` gives from it may only be compared; to look a record up and show it, make the key with
  `seachest_cmac()`. In the same way, what stands at a place or under a key that input gave counts as what input gave,
  so arithmetic on it is derived.
- A derived value may not reach the program's outside: `print()`, a file, a command, a socket, a display, or
  the exit status, whether by `exit()` or as the answer of `main()`. The error names the place.
- Between actors a value keeps this mark: in a message, a spawn or an answer, whole or inside a list, a map or a
  record, and in a field until a later turn. What an actor asks of the outside with a `start_` function leaves the program
  as by the call that waits, so neither the data nor the milliseconds of `start_timer()` may be derived, nor may
  `set_exit_status()` be given what is. What such a request is answered with, input gave. A timer's answer is the time,
  and counts as what input gave when input said how long to wait. `sealed_seal()` encrypts with a key, so the datagram it
  makes may be sent whatever is in it, as with `sealed_send()`.
- A comparison, also `<` and `>`, answers `true` or `false`, and that is not derived. It may choose what the program does, within
  the rules on text that input chooses. `hash_verify()` and the verifiers of `lib/seachest/api.cap` answer so.
- To store or send a digest of input, use a key: `seachest_cmac()`. `hash_password()` and `seachest_pbkdf2()`,
  which are slow and salted, are made to be stored, and are allowed.
- A count is not derived: how many elements a list holds, how often a loop ran, and arithmetic on either. The
  length of a text that input gave is what input gave: it may be printed, and a sum with it may not.

A program's own arithmetic on a number that a user typed can therefore not be printed, not even plus one. The
program can print the number and compare it. Some ordinary programs are written another way for this:

| Refused | Write |
|---|---|
| A menu numbered from 1: `println(menu[v - 1])` | `for (int i = 0; i < menu.len(); i += 1) { if (i + 1 == v) { println(menu[i]); } }` |
| A tally per word or number: `t.set(k, n + 1)`, printed later | A `Map<Count>`, and `count_add()` (below) |
| A record kept under `hash(token)`, found and shown | The key made with `seachest_cmac()` |
| A name cut at a place counted from its end: `name.slice(0, name.len() - 4)` | `text_split()` of `lib/std/text.cap`, or a validator for the part |

There is no way to declare a derived value safe, because the same way
would let a digest out. Two libraries, which the compiler knows by the content of their files, compute with input
on a program's behalf (decisions of David, 27 December 2026):

- **The drawing library** ([Shroud](SHROUD.md)). A picture is computed from fonts, from text and from where the
  pointer is, and it may be shown and saved. Text that input gave is drawn with `draw_text()` or a widget, and a
  shape may be drawn at a place that input gave. What the program computed itself is derived still: neither a
  digest nor the program's own sum can be drawn, as text, as a place or as a color. What the library hands back to
  the program, from a function or in a record, is derived too, so a program cannot have its sums done there. The
  exceptions are what an event or a window says, such as the key pressed or a slider's value, and the size that
  the program gave a picture. Where the pointer is may be compared, and given back to the library in its event.
- **The counting type** (`import std "count"`, `lib/std/count.cap`), for a stock, a balance or a tally that is
  read, changed and saved. A `Count` is a quantity from 0 to a million million. `count_read()` takes it from text
  and `count_of()` from a number; `count_add()` and `count_take()` give a new `Count`, or `none` where the sum
  would leave that range; `count_equal()`, `count_below()` and `count_at_least()` compare; `count_text()` and
  `count_padded()` write it out, and that text may be stored and shown. There is no multiplication, division,
  remainder or bit operation. A `Count` made of a derived value, such as a letter's number, is derived.

  The limit: a program written for the purpose can multiply by adding many times, divide by comparing, and move
  decimal digits about as text, so its author can still build a scramble of *numbers* from these pieces. The type
  keeps that from happening by accident. It does not make it impossible.

**Compilers.** What a compiler computes from the source it is given is its answer, so the compiler's own tools
are not held to this rule: a program is one of them when the compiler pins the text of the file that holds its
`main()` as a privileged module (the compiler, its formatter, language server and native drivers). Such a file
keeps its privilege only while everything it runs is pinned too, so no other program can be one, whatever it
includes. The evaluators that the compiler's tests build to run other programs are named to the test compiler
(`--privileged-tests`), an option that the released compiler refuses. The pinned tests of Seachest may print
the digests of known inputs, in the test compiler alone.

What the rule does not see: a value rebuilt from yes-or-no comparisons, as by counting up to it in a loop; a
length, such as that of a text cut at a computed place or of a list that was picked by one and added to; how many messages were sent, or how long something took; or a count laid out as text, as for text that input
chooses, above. A program written to let a digest out this way can still do so. What an audited decoder (its
text is pinned) reads out of input is input still, not derived; the steps that `regex_match()` and `regex_search()` are allowed decide only whether
there is an answer; what a clock answers is not something that
input gave; and a digest under a key that the program itself wrote down counts as a digest with a key.

## Built-in functions

| Function | Notes |
|---|---|
| `print(s)`, `println(s)` | `string` or `LogText`. Direct `Html`/`CsvText` output is rejected (CWE-116); explicitly re-encode with `escape_log()`. `Tainted` → CWE-117, `Secret` → CWE-532. **The terminal is a sink (S1 of [SINK-TYPES-V0.1.md](proposals/SINK-TYPES-V0.1.md)) and the compiler does the encoding:** every part of the argument that is computed at run time passes through `escape_log()`; fixed text (a literal, a `const`, a constant parameter, `int_to_str()` or an interpolated `int` or `bool`) and `LogText` are written as they stand. Inside a closure, a captured constant parameter is an ordinary value and is encoded. So `println("user " + name)` cannot carry a control byte or a line break from `name` to the terminal, and nothing has to be written for that. A literal keeps its own line breaks; a line break inside a computed value shows as `\x0a`. Output that another program reads goes through `stdout_write()` instead |
| `int_to_str(i)`, `char_str(c)` | of an `int`: a `string`. Of a `ByteInt`: `int_to_str()` gives `LogText` and `char_str()` gives `Tainted` (see `ByteInt`) |
| `args(max_count, max_bytes, max_total)` → `List<Tainted>` | command-line arguments, **untrusted input** for every caller ([SINK-TYPES-PATHS-V0.1.md](proposals/SINK-TYPES-PATHS-V0.1.md) C13): the operator is authority, not a source of well-formed text. Comparing an argument with fixed text (`a[i] == "--release"`) is allowed; text comes out of one through a validator or escaper, and a file it names is opened by its position (`host_arg_directory`, `host_arg_parent`, `arg_name`), never by its text. Within explicit bounds: at most `max_count` arguments (≤ 4,096), each at most `max_bytes` bytes (≤ 2^20) and `max_total` bytes together (≤ 2^24). Bounds outside those ranges, or arguments beyond them, stop the program (CWE-789) before anything is allocated |
| `read_line(max)` → `Tainted?` | untrusted input, with an explicit byte limit. (Files are read with `dir_read` beneath a `Directory`; `read_file`, `write_file`, `write_html_file`, `write_log_file`, `write_csv_file`, `workspace_open`, `workspace_read_file`, `workspace_close` and the string form `host_directory(root, …)` are removed by [SINK-TYPES-PATHS-V0.1.md](proposals/SINK-TYPES-PATHS-V0.1.md): no file operation takes a string. Their names are reserved for one release and say what replaces them.) The compiler and its tools read source files of at most 16 MiB. `read_line` gives one line without its `\n`, every byte kept (NUL included), or `none` at end of input. `max` must be 0..1,048,576 (otherwise CWE-789); a line whose payload exceeds `max` bytes, excluding the terminating newline, stops the program (CWE-789) before the next byte is appended |
| `read_bytes(n)` → `Tainted?`, `flush()` | `read_bytes` reads exactly `n` bytes of standard input (fewer only if the input ends first), every byte kept, or gives `none` at end of input; `read_bytes(0)` is `""`. `n` outside 0..2^30 stops the program (CWE-789); memory grows with the bytes read, not with `n`. `flush()` writes out everything printed so far, for programs that converse over a pipe (a language server, say) |
| `join(list, sep)`, `exit(code)`, `assert(cond)` | `List<string>` joins to `string`; `List<Tainted>` joins to `Tainted` and preserves untrusted provenance; `List<CSource>` joins to `CSource`, and its separator must then be fixed text that is not empty and begins and ends with a separator byte; `List<CChunk>` joins to `CChunk`, with a fixed separator that is empty or ends with a separator byte (CWE-116; see the `CSource` and `CChunk` rows). The runtime computes the output size and allocates the result once. `exit(code)` ends the program with status `code`, which must be in 0..255: any other stops it with CWE-681 (status 101), and a literal outside 0..255 is refused when compiled (see "Memory and limits"). |
| `validate_ident(t)` → `string?`, `validate_int(t)` → `int?` | validators: the safe ways out of `Tainted`. An identifier is 1 to 255 ASCII letters, digits and `_`, not starting with a digit. Where an `Arg?` is wanted (an initialiser, a `return`, an argument and the other value positions), a `validate_ident()` call gives `Arg?`: no call of `run()` accepts it in this version (decision S3a), and it returns there with declared program interfaces. It is the only validator that gives an `Arg` |
| `escape_html(t)` → `Html`, `escape_log(t)` → `LogText`, `escape_c(t)` → `string` | escapers. `escape_c()` gives the body of a C string literal as a `string`: no sink accepts it and nothing takes it as C source, because a body is C only between quotes and whether a `string` is a well-formed body could only be checked at run time. `c_string()` gives the whole literal as `CSource` from the bytes themselves. `escape_log()` may explicitly re-encode an existing contextual value (`Html`, `CsvText` or `LogText`) for terminal/log output. `escape_html()` output is safe in element text and in a quoted attribute value; joined to literal HTML in the same expression, it is an error (CWE-79) inside a tag outside a quoted value, in an event-handler (`on…`) or URL or style attribute (`href`, `src`, `action`, `style` and others), or inside `<script>`, `<style>` or a comment |
| `trust` | removed (decision S0 of [SINK-TYPES-V0.1.md](proposals/SINK-TYPES-V0.1.md)): no declaration makes input trusted. The name is reserved, and using it is an error (CWE-20) in every build that names the validators and escapers |
| `validate_path(t)` → `RelPath?`, `validate_name(t)` → `PathName?` | from `Tainted` or `string`: the way text computed at run time becomes a path. `validate_name` accepts one name (see `RelPath`, `PathName` under Types); `validate_path` one or more names joined by `/`, at most 4,096 bytes, so never absolute, empty or up (CWE-22), never beginning with `-` (CWE-88), and each name the file it spells on every target (`...`, `..namedfork`: CWE-32, 33, 72; a trailing `.`: CWE-42, 43; a device: CWE-66, 67; `._x`: AppleDouble). `.hidden`, `a..b`, `CONSOLE`, `LPT10`, `my notes.txt` and `résumé.txt` are accepted. Validation is not confinement: the operations beneath a `Directory` are |
| `path_join(a, b, ...)` → `RelPath`, `path_text(p)` → `string` | `path_join` takes two or more paths (fixed text that is a valid path is one) and joins them with `/`; it is the only way to write a separator into a path. `path_text` gives a path's text, which is a `string` from then on |
| `validate_range(t, min, max)` → `int?` | an integer within bounds (CWE-1284) |
| `c_ident(prefix, name)` → `CSource` | one C identifier: `prefix` followed by `name`. `prefix` is a string literal that **begins with `cv_`** (David, 10 December 2026: "'sve_' does not begin with cv_", CWE-94), the namespace of the names C source built as CSource makes, which no C implementation, header or the runtime defines (`tests/unit/emitter_prefixes.py`, `tools/gen_c_macros.py`): the emitter writes `cv_u_x`, `cv_fn_main`, `cv_St_List`, `cv_t12`. It is a letter, then letters, digits or underscores, ending in an underscore, and not the beginning of a C or C++ keyword such as `static_assert` or `and_eq` (CWE-94 otherwise, at compile time; these are reported before the namespace), so the result is never a keyword or a reserved identifier. A prefix may not begin with `CAPSTAN_`: those are the names of the macros fixed text may define, so no result is the name of one. `name` is a `string` of one or more bytes in `[A-Za-z0-9_]`; any other name stops the program (CWE-94). **A numbered name:** when the name argument is written `int_to_str(n)`, the prefix need not end in an underscore, but it must hold one: it is a letter, or an underscore and a lowercase letter, followed by letters, digits or underscores, with an underscore among them (`c_ident("cv_t", int_to_str(n))` is `cv_t12`; `c_ident("i", int_to_str(386))` is refused, because `i386`, `R3000`, `mc68000`, `unix` and `linux` are names some targets predefine as macros and none of them has an underscore). So every `c_ident()` result has an underscore in it. No C or C++ keyword is such a prefix followed by digits, and every prefix is in `cv_`, so no result is the name of a macro (`CAP_`, `S_`, `st_`, `sve_`, `ITIMER_` are refused; `INT64_` and `va_` with "begins a macro of the C headers"; reviews rv13 and rv15); a negative `n` stops the program, as any name with a `-` does. A name that begins with an underscore is reserved at file scope in C |
| `c_digits(n)` → `CSource` | the decimal digits of a non-negative `int`: one number. It is not the tail of a name written as fixed text (`"_t" + c_digits(n)` is refused: fixed text that ends in a letter may not meet a token); a numbered name is `c_ident("_t", int_to_str(n))`. A negative `n` stops the program (CWE-94). A signed constant is written around it, as `c_int()` in `compiler/codegen.cap` does |
| `c_string(t)` → `CSource` | one C string literal, quotes included, holding exactly the bytes of a `string` or `Tainted` value: a double quote and a backslash are escaped, `?` is written `\?` (no trigraph can form) and every byte outside printable ASCII, NUL and line breaks included, is three octal digits (the longest octal escape, so a digit after it is not absorbed). A `/` that follows `*` and a `*` that follows `/` are written in octal as well, so the token holds neither `*/` nor `/*` and cannot close or open a comment it is written in. An apostrophe is written in octal too (`\047`): C23 and C++14 read one after a number as a digit separator, and the token holds none. It refuses no input: escaping and quoting are one function, and there is no constructor from text that is already escaped. Only the runtime's limit on the length of a string applies (CWE-789) |
| `bytes("...")` → `Bytes` | the bytes of **fixed text**: the argument is a constant parameter (a string literal, a `const`, a constant parameter of the enclosing function, a join of those); text computed at run time is refused here and goes through `bytes_of_text()`. A literal's escapes are `\n`, `\t`, `\r`, `\0`, `\\`, `\"` and `\'`; other byte values come from `bytes_of_list()` |
| `bytes_of_text(t)` → `Bytes` | the bytes of any text, as they are: a `string`, `Tainted` or a text type. A `Secret` is refused (CWE-200). No encoding step exists, because a `string` is already a byte string. It may take any text because nothing accepts `Bytes` as text or as file content |
| `bytes_of_list(list)` → `Bytes?` | one byte per element of a `List<int>` or a `List<ByteInt>`, or `none` if any element is outside 0..255. A list longer than 2^30 stops the program (CWE-789) |
| `text_of_bytes(b)` → `Tainted?` | the decoder, and the only way from `Bytes` to text. **Constraints:** one argument of type `Bytes` (CWE-704 for text or a `ByteBuffer`). **Semantics:** the text with exactly the bytes of `b` when they are well-formed UTF-8 (Unicode 15, table 3-7: no overlong form, no surrogate, nothing above U+10FFFF, no truncated sequence) and hold no NUL byte; `none` otherwise. The empty sequence is the empty text. The three implementations (C runtime, native runtime, stage 0) agree byte for byte (`tests/unit/bytes_agree.py`). The result is `Tainted`: decoding says the bytes are text, not that the text is safe, so a validator (`validate_ident()`, `validate_path()`, `validate_int()`, `validate_range()`) or an escaper comes before any sink |
| `byte_buffer(capacity)` → `ByteBuffer` | an empty buffer with room for `capacity` bytes before it grows; `capacity` outside 0..2^30 stops the program (CWE-789) |
| `b.len()`, `b.at(i)`, `b.slice(a, c)`, `b == other`, `b != other` on `Bytes` | `len` and `at` give a `ByteInt` (`at`: the byte, 0..255); a position or a bound is an `int` or a `ByteInt`; `at` and stops outside `0..len()-1`; `slice` needs `0 <= a <= c <= len()` (both CWE-125); `==` compares lengths and contents with another `Bytes` only, and gives a `Tainted bool` |
| `buf.len()`, `buf.at(i)`, `buf.set(i, v)`, `buf.push(v)`, `buf.append(bytes)`, `buf.freeze()` on `ByteBuffer` | `len` and `at` give a `ByteInt`; a position and a byte value are an `int` or a `ByteInt`. `at` and `set` reach only positions below `len()`, whatever the capacity (CWE-125 for `at`, CWE-787 for `set`); `push` and `set` stop when `v` is outside 0..255 (CWE-704), as `char_str()` does; `append` takes `Bytes` only. A buffer holds at most 2^30 bytes; growing past that stops the program (CWE-789). `freeze()` gives the buffer's bytes as a `Bytes` and leaves the buffer empty, so the `Bytes` cannot change afterwards. Behind a route's loader or policy `push`, `set`, `append` and `freeze` are refused, like a collection's mutating methods |
| `escape_csv(t)` → `CsvText` | one quoted CSV field, with formula leaders (including leading whitespace and supported full-width variants) neutralised (CWE-1236). Two results may not be joined with nothing between them (`"a""b"` would be the one field `a"b`): the separator is written between them as fixed text (CWE-116) |
| `escape_json(t)` → `string` | the contents of a JSON string literal, without the quotes (CWE-116): `"` and `\` escaped; controls, DEL, `<`, `>`, `&`, U+2028 and U+2029 as `\uXXXX`, so the text is safe inside an HTML `<script>` too (CWE-79); valid UTF-8 kept; each invalid byte becomes U+FFFD, so the result is always valid JSON |
| `taint_char(c)` → `Tainted` | the one-byte text with byte value `c` (an `int` or a `ByteInt`, 0..255, otherwise the program stops with CWE-704), still untrusted: for decoding escapes (`%41`, `\u0041`) in untrusted text without laundering it. `char_str()` of a byte of untrusted text is rejected (CWE-20) |
| `taint(s)` → `Tainted` | marks a value as untrusted (useful in tests) |
| `build_source_pins()` → `string` | the SHA-256 digests of the text of every file of the program being compiled, sorted and joined by `,`, written into the program as a literal when it is built (decision 16). The compiler compares its own value with the pins of the program it is compiling: they are equal only when it compiles exactly its own sources |
| `unmark(n)` → `int` or `bool` | an audited decoder's unmarking of a number it decoded ([IMPLICIT-FLOW-V0.1.md](proposals/IMPLICIT-FLOW-V0.1.md) R7, decision 10 of 13 December 2026): `n` must be a `Tainted int` or `Tainted bool`, never text, bytes, a list or an optional (CWE-20), and the call is allowed only in the compiler's own whole pinned program (recorded for review under decision 10; decision 16): the program being compiled must consist of exactly the files the compiler was built from, compared by the SHA-256 of their text (`build_source_pins()`), so no other program gets it, even one that includes some or all of the compiler's files verbatim (CWE-20). In that program every file also counts as an audited decoder (decision 16). Each call is reported as `warning[AUDIT]` in every build. The number stays input for the laundering analysis: `char_str()` of it, and trusted text selected by it, are refused (CWE-20), in the decoder and in any module its exports reach. `tests/run.sh` checks every pin against its file, that pinned files lie under `lib/std/`, `lib/net/`, `lib/shackle/`, `lib/shroud/`, `compiler/` or `tools/`, and that the number of `unmark()` sites outside `tests/` equals `tests/unmark_ceiling.txt` (`scripts/decoder-pins.py`) |
| `wrapping_add(a, b)`, `wrapping_sub(a, b)`, `wrapping_mul(a, b)` → `int` | arithmetic modulo 2^64; never stops |
| `wrapping_shl(a, n)` → `int` | `a << n` modulo 2^64; `n` must be 0..63 (CWE-1335) |
| `sql_query("literal", params...)` | query text must be a literal; values are bound parameters |
| `run("program", args...)` | no shell; arguments are passed separately, each as one argument of the program. **Constraints.** (1) The program is a string literal (CWE-78). (2) Neither it nor the fixed text of any argument holds a NUL (CWE-158: the operating system reads the name, and the program each argument, up to the NUL). (3) **Every argument is an `Arg`** (see its row), and has one of two forms. *Fixed text*: a string literal, a `const`, a constant parameter of the enclosing function, a join of those, or an `int` literal that is not negative (`8080`), which the compiler converts. Fixed text stands anywhere: it is an option, a subcommand, a file name, `"--"`. *An option written with its value*: a join whose fixed text, as written in the call (literals and constants, read from the left; a constant parameter, an `Arg` value and a function result are not read), begins with `--`, a name, and `=`. The name is one or more letters, digits, `-` and `_`, the first a letter or a digit, with no escaped byte. What follows that `=` is the option's value and may hold **data, which in this version is a number and nothing else** (decision S3a): `int_to_str(n)` or an interpolated `int`, with fixed text between them (`"--lines=" + int_to_str(n)`, `$"--range={a},{b}"`). A `validate_ident()` result, any other `Arg` value whose text the call does not show (a variable, field, element, parameter or function result) and an interpolated `bool` are refused there (CWE-88): a word made from data can name a program that the program runs (`tar --to-command=`, `--checkpoint-action=exec=`, `--use-compress-program=`, `sort --compress-program=`, `rsync --rsh=`, `man --pager=`, `wget --use-askpass=`, `nmap --script=`, `gcc --specs=`), and no list of programs or options can know them all. (4) **Data stands nowhere else.** An argument that is not fixed text and does not begin with such an option is refused (CWE-88): an `int` that is not a literal (`n`, `8000 + 80`, `-9`), an `Arg` variable, field, element, parameter or function result, and a join such as `w + "_backup"`, `"pre_" + w`, `"-n=" + w` (one dash), `"--user" + w` (no `=`), `lead + w` for a constant parameter or an `Arg` named `lead`. (5) An option that holds data does not follow an argument that is, or may be, exactly `"--"` (the literal, a constant with that value, a constant parameter whose text is not read): after `"--"` a program reads every argument as a word of its own (CWE-88). (6) **A number in an option's value must not be negative**: it is checked when the argument is made, and a negative number stops the program (CWE-88, `run() argument number is negative`), because a negative number can carry a meaning of its own (`--pid=-1`). (7) A `string` computed at run time, `Tainted` input, a `Secret` (CWE-532), a `ByteInt` and text of another text type are refused in every position (CWE-88, CWE-116), in an option's value too. A `RelPath` or `PathName` is never an argument (CWE-88): what a path means to another program is that program's interface, and none is declared (decision S3a). **Semantics.** The program receives the arguments in order, each exactly the bytes of its `Arg`. (In this version `run()` prints the program and its arguments and starts nothing.) **What the rule gives.** Every argument that the program can read as a word of its own (a subcommand, a file name, a command for it to start, a process number, an option's name) is text the programmer wrote; data reaches the program only after the `=` of a long option whose name the programmer wrote. Data there is decimal digits, and the fixed text the programmer put between numbers: no letter, sign, space, comma, `=`, `/`, `@` or quote comes from data, so data never names a program, a file, a script or an option, and a program that splits an option's value splits it where the programmer wrote the separator. That holds for every program, because it is a property of the call, not of a list of programs. **Defence in depth.** If the program is a known shell, interpreter, launcher, loader, build tool or package manager (`sh`, `bash`, `env`, `xargs`, `sudo`, `ssh`, `ssh-agent`, `nice`, `timeout`, `python…`, `perl…`, `node`, `java`, `git`, `make`, `ninja`, `cargo`, `npm`, `systemctl`, `ccache`, `qemu-…`, `wine…`, `i386`, `x86_64`, `uname26`, `py`, `R`, `sqlite3`, `lldb`, `psql`, every `ld-linux…`, `ld-musl…` and `ld64.so…` loader, and others; matched on the file name alone, whatever the directory, so `/opt/homebrew/bin/genv` is `genv`; in any letter case; without `.exe`; as written and with version suffixes such as `8.6` or `-5.2` and architecture or build suffixes such as `-x86_64`, `_amd64`, `-armv7l`, `.static` or `-musl` taken off one at a time (`busybox-x86_64` is `busybox`); and with or without the `g` that Homebrew puts before a GNU tool), every argument must be a string literal (CWE-78): no option's value holds data there either. The list is not what the guarantee rests on and cannot be complete; it errs on the side of refusing (the `g` rule also covers `gperf`). **Diagnostics.** `error[CWE-88]: this argument of run() holds data … and data stands only as the value of a long option written before it in the same argument`; `error[CWE-88]: a number computed at run time is data …` for an `int` argument; `error[CWE-88]: this argument of run() holds data and follows "--" …`; `error[CWE-88]: in this version run() takes data only as a number in an option's value …` for a validated identifier or another `Arg` value in an option's value; `error[CWE-88]: … cannot be an argument of run() (Arg)` for computed text and untrusted input; at run time, `run() argument number is negative [CWE-88 prevented]`. **Not in this version.** A data argument that is a word of its own (`run("id", who)`, `run("kill", "--", pid)`, a file name), and any word made from data in an option's value (`"--user=" + who`), are refused, not accepted with a caveat: whether a program treats a given word as a name, a number or a command is a fact about that program, and the call does not state it. Such arguments return with a declared program interface (decision S3a: programs declare their interfaces first), in which each position of a program's command line has a kind (operand of a stated type, option, subcommand) that the checker can hold the call to. Single-dash options with values (`-n5`, `-n=5`) are not accepted for data either: write the long form |
| `secret_env("NAME", max)` → `Secret?`, `secret_eq(secret, other)` | `secret_env` is callable only in `main` or a test (CWE-250, CWE-526): main reads the Secret and hands it on, so no other code reads the environment; a name it reads may not also be granted by a `host_env` (CWE-200), and gives `none` in a set-ID process. Environment variable names must be string literals without embedded NUL (CWE-158) and portable names as for `host_env` (CWE-732); a value longer than `max` bytes (0..2^20) stops the program (CWE-789); `secret_env` copies the value into a managed Secret but does not remove the host process-environment copy; `secret_eq` comparison is content-independent for equal-length inputs, with operand lengths public |
| `hash(x)`, `hash_verify(x, h)` | integrity hashing with the newest hash scheme (see [Hash and password schemes](#hash-and-password-schemes)); output tagged `cap1$sha256$…`; `hash_verify` accepts only tags in the scheme table; not for passwords (CWE-916): an argument that is `Tainted` (validate it, or hash the data with `seachest_digest()` of `lib/seachest/api.cap` if it is no password), names a password-like variable or field, or is a local assigned (directly or through other locals) from one or from `secret_env()` is rejected; `hash()` of a `Secret` is an error (CWE-532), `hash_verify()` of one is allowed. A hash of anything that input gave may only be compared (see [What is computed from input](#what-is-computed-from-input-may-only-be-compared)) |
| `hash_password(p)`, `verify_password(p, h)`, `needs_rehash(h)` | `hash_password` uses the newest password scheme (today PBKDF2-SHA256, 600,000 iterations) and the record carries it; `verify_password` accepts any scheme still in the table; `needs_rehash` is true unless the record uses the newest. See [Hash and password schemes](#hash-and-password-schemes) |
| `os_random_bytes(n)` → `List<int>` | `n` (1..256) bytes of operating-system randomness (`/dev/urandom`, `getrandom`), mixed into Seachest's DRBG personalisation string and never credited as entropy. Only source files in `lib/seachest/` may call it (CWE-330); programs use `seachest_random()` from `lib/seachest/api.cap`, which runs the DRBG's self-test and the SP 800-90B health tests. A count outside 1..256 stops the program (CWE-789); without secure randomness the program stops with status 103 |
| `seachest_clock_ns()` → `int` | a monotonic clock in nanoseconds (`CLOCK_MONOTONIC`, or on macOS the raw uptime clock, since macOS's `CLOCK_MONOTONIC` counts whole microseconds; 0 if it cannot be read), for Seachest's CPU-jitter noise source and its timing measurements. Only Seachest's own `jitter.cap` (byte-identical to the embedded copy) and, in a build passed `--seachest-tests`, Seachest's tests whose text the compiler pins (the Makefile's `PRIV_SEACHEST_TESTS`; never by path) may call it (CWE-284). `jitter.cap`'s per-sample functions are private: its exported entry points take their samples back to back, after a fresh clock read and a discarded sample, so no program gains a fine-grained timer through the module |
| `seachest_test_build()` → `bool` | whether the program was compiled with `--seachest-tests` (a build of Seachest's own tests, by the test compiler `build/capstanc-test`; the production compiler has no such option, and the compiler itself is built without it). The checker replaces the call with the constant, so no backend or run-time setting is involved. Seachest reports no result as approved in such a build. Only source files in `lib/seachest/` may call it (CWE-284) |
| `seachest_jitter_steps(steps)` → `int` | the CPU-jitter noise source's calibration, kept for the process: the walk length (a power of two from 1,024 to 65,536) that the first source to calibrate chose. It is written once; `0` reads it, and `0` back means no source has calibrated yet. Any other value stops the program (CWE-682). The native runtime clears it at start-up. Only Seachest's own `jitter.cap` and, in a build passed `--seachest-tests`, Seachest's tests may call it (CWE-284) |
| `seachest_darwin()` → `int` | 1 when the program runs on macOS (Darwin, any architecture), else 0: Seachest credits its CPU-jitter noise source with 2 bits of min-entropy per sample on macOS and 3 elsewhere, and derives its health-test cutoffs and the samples it conditions per block from that figure. The C runtime answers 1 when the C compiler defines `__APPLE__` or `__MACH__`, and otherwise asks `uname()` at run time: a system named `Darwin` counts, and a `uname()` failure counts as Darwin. The native runtime, which targets only Linux, always answers 0. It takes no argument and reads no environment variable, and no program text changes it. Only source files in `lib/seachest/` and, in a build passed `--seachest-tests`, Seachest's tests may call it (CWE-284) |
| `host_stdout()` → `StandardOutput?`, `stdout_write(out, data)` → `int` | standard output as a **data channel** (S1 of [SINK-TYPES-V0.1.md](proposals/SINK-TYPES-V0.1.md)): `stdout_write` writes `data` as given and flushes, for output another program reads (a protocol stream, JSON, generated code). `print()` is for a terminal or a log and encodes what it is given. `host_stdout` is an issuer, callable only in `main` or a test (CWE-250), on every platform; `data` is fixed text, a value of a text type, `FileBytes`, or a string joined from fixed text, numbers and `escape_json()` results; any other string computed at run time is refused (CWE-116), so text rebuilt from input byte by byte is not written as it stands. Returns 0 or a negative HostError; ignoring the result is warning CWE-252. Both share one buffer with `print()`, so output keeps its order |
| `host_display()` → `DisplayConnection?`, `host_shm(ceiling)` → `ShmAuthority?`, `host_clock()` → `MonotonicClock?` | host-authority issuers, callable only in `main` or a test (CWE-250). `host_display` connects to the session's Wayland socket (`$WAYLAND_DISPLAY`, relative to `$XDG_RUNTIME_DIR` unless absolute); `host_shm` grants a live shared-memory budget of 1..2^30 bytes. Both are Linux only; elsewhere they give `none`. `host_clock` works on Linux and macOS, and its clock stands still while the machine is suspended |
| `display_send(c, bytes, shm?, timeout_ms)` → `int`, `display_receive(c, max, timeout_ms)` → `Tainted?`, `display_status(c)` → `int` | `display_send` sends all of `bytes`, a `Bytes` of 1..2^20 bytes, attaching `shm`'s descriptor once, and gives 0; on any failure it gives a negative HostError and poisons the connection, so partial bytes or a committed descriptor are never resent. `display_receive` gives up to `max` (1..2^20) bytes, `""` on timeout, or `none` once the peer closed or the connection is poisoned; a descriptor from the peer is a protocol violation (closed, connection poisoned). Timeouts are 0..60,000 ms, measured against an absolute monotonic deadline |
| `display_expect_fd(c)` → `int`, `display_read_fd(c, size, max)` → `Tainted?` | inbound descriptors, such as the keymap of `wl_keyboard.keymap`. `display_expect_fd` announces exactly one descriptor: 0; the connection's status if it is poisoned or closed; or `HOST_INVALID_ARGUMENT` (-1) if one is already expected or held. A later `display_receive` keeps that one descriptor (close-on-exec, never visible to the program) if it arrives alone while none is held. Any other inbound descriptor is closed and poisons the connection (`HOST_PROTOCOL_VIOLATION`). `display_read_fd` gives the held descriptor's first `size` bytes, read from offset 0, as untrusted text, and closes the descriptor exactly once on every path. It needs `0 <= size <= max <= 2^20`, and `max` must be an integer literal or a named constant (CWE-789). It gives `none` with the connection unchanged if no descriptor is held (none announced, or already read). It gives `none` and poisons the connection with `HOST_LIMIT_EXCEEDED` if `size`/`max` are out of range, and with `HOST_PROTOCOL_VIOLATION` if the descriptor is not a regular file of at least `size` bytes, or a read fails or ends early: a pipe or socket is refused, never read, so it never blocks. Ignoring `display_expect_fd`'s result is warning CWE-252 |
| `shm_create(auth, n)` → `SharedMemory?`, `shm_write_pixels(m, offset, px, first, count)` → `int` | an anonymous, sealed (no grow, no shrink) object of exactly `n` bytes within the authority's remaining budget; `shm_write_pixels` writes the low 32 bits of each `int` or `Tainted int` as little-endian words, range-checked before any write; 0 or a negative HostError |
| `host_env("NAMES")` → `Environment?`, `env_get(e, "NAME", max)` → `Tainted?` | environment variables as a capability ([ENV-CAPABILITY-V0.1.md](proposals/ENV-CAPABILITY-V0.1.md)). `host_env` is an issuer, callable only in `main` or a test (CWE-250); `NAMES` must be a string literal of 1..32 distinct names separated by commas, each a letter or `_` followed by letters, digits and `_`, at most 128 bytes (CWE-732), and gives `none` in a set-user-ID or set-group-ID process, whose environment belongs to its less privileged caller. `env_get`'s name must be a literal that some `host_env` in the program grants, outside tests for code outside tests when the program has a `main` (compile time, CWE-862); a name the given Environment does not grant, or a closed Environment, stops the program (CWE-862, CWE-672). The value is `Tainted` (CWE-20), `none` if the variable is not set and `""` if it is set and empty; a limit outside 0..2^20 or a longer value stops the program (CWE-789). Nothing sets or unsets a variable (thread safety; CWE-426, CWE-427). `Environment` is Move |
| `host_start_directory("rights")`, `host_arg_directory(i, "rights")`, `host_arg_parent(i, "rights")`, `host_temp_directory()` → `Directory?`; `arg_name(i)` → `PathName?` | the root issuers ([SINK-TYPES-PATHS-V0.1.md](proposals/SINK-TYPES-PATHS-V0.1.md)): callable only in `main` or a test (CWE-250), rights a literal (CWE-732), and none takes text from the program. `host_start_directory` is the directory the program was started in; `host_arg_directory(i, …)` the directory command-line argument `i` names (`i` is a position in `args()`), and `host_arg_parent(i, …)` the directory that holds the file argument `i` names, whose name there is `arg_name(i)` (none if the argument's last name is not a name). No runtime opens a path from the command line (decision 18): whatever launches the program opens the directory, resolved once as the operator's shell would (relative to the start directory, links followed), and passes it already open, as WASI preopens are; `bin/capstan-launch` does this for every argument (the directory it names, if it is one, and the directory that holds its last name), `bin/capstan run` and the toolchain programs run through it, and the runtime issues only a duplicate, close-on-exec, of a descriptor listed by number in `CAPSTAN_PREOPENS` (`PID:DIGEST;I:K:F,...`; `K` is `d` for `host_arg_directory`, `p` for `host_arg_parent`), read once before `main` and refused whole unless it is bound to this process ID and a digest of these arguments and every descriptor is then an open directory ([SINK-TYPES-PATHS-V0.1.md](proposals/SINK-TYPES-PATHS-V0.1.md) section 2.1). A program run without a launcher gets none from these two. The file's own name is opened only beneath the passed directory and never followed. In a set-user-ID or set-group-ID process these three give none. `host_temp_directory` is a new, empty directory with a random name, mode 0700, created exclusively in the system's temporary location (`/tmp`; `/private/tmp` on macOS; never `$TMPDIR`), with every right, removed at `host_close` if it is empty |
| `dir_sub(d, rel, "rights")` → `Directory?` | std/fs directory capabilities, on both backends. `rights` (here and in the issuers) must be a string literal of `read`, `write`, `create` and `list`, comma-separated, each at most once (CWE-732). `dir_sub` opens the subdirectory `rel` (a `RelPath`) with at most its parent's rights (asking for more gives none and `HOST_FS_DENIED`); closing a Directory revokes every Directory made from it. Linux and macOS (component-wise `openat` with `O_NOFOLLOW`; `/tmp` and `/var` are symlinks on macOS, so name `/private/tmp`), and stage 0 on both; elsewhere every issuer gives `none` |
| `dir_read(d, rel, max)` → `Tainted?`, `dir_list(d, rel, max)`, `dir_list(d, max)` → `List<Tainted>?` | `rel` is a `RelPath`, resolved beneath `d` one component at a time, each opened without following a symlink relative to the descriptor of the one before, with no symlink (at any component), magic link or mount crossing. **Exact names:** each component must be, byte for byte, the name stored in the directory it is looked up in; where the file system would match another spelling (case folding, a normalisation form, an 8.3 short name) the operation fails with `HOST_FS_NAME_COLLISION` (-24) instead of reaching that entry, on every operation and every file system. Where a directory may fold names and cannot be listed (search permission only), the stored spelling cannot be learned, so a name is accepted only where it is provably exact: on a directory that may fold as Linux's utf8 casefolding does (ext4, f2fs, tmpfs), a probe spelling that every kernel's tables fold together with the name (from code points Unicode 3.2 assigned) must miss, or else the name must not be reached with U+00AD inserted (the kernel drops default-ignorable code points) and must be the only spelling of its fold key under the pinned UCD 15.1.0 (full case folding and canonical decomposition, generated into every runtime); `1;2` is never taken for exact, since U+037E folds to `;`. On xfs, the ascii-ci flag is read and, where it is set or unreadable, a case-swapped probe decides. Each component is one name opened beneath the one before with no link, magic link or mount crossing (a bind mount included); a directory needs only search permission to be passed through, and is listed (the entry must hold the name and the inode reached) only where its file system may match another spelling; a directory that may and cannot be listed is refused. `dir_read` needs `read`, reads only a regular file with one link and at most `max` (0..2^30) bytes, and never opens a FIFO, device or socket for reading, so it cannot block. `dir_list` needs `list` and gives the names in `rel` (`dir_list(d, max)` for `d` itself), sorted by bytes, without `.` and `..`, or none past `max` (1..2^20) names. Both are untrusted input; on none, `dir_error(d)` says why |
| `dir_write(d, rel, data)`, `dir_create(d, rel, data)`, `dir_make(d, rel)`, `dir_remove(d, rel)`, `dir_remove_dir(d, rel)` → `int` | 0 or a negative error. `dir_write` replaces a regular file atomically (temporary file in the same directory, fsync, rename, directory fsync), needing `write`, or `create` for a new file; it never follows or replaces a symlink. A new file (by `dir_write` or `dir_create`) is given its name by a rename that never replaces whatever appeared meanwhile (`renameat2` with `RENAME_NOREPLACE` on Linux, `renameatx_np` with `RENAME_EXCL` on macOS, else a hard link), keeping the temporary file's mode; on a file system with neither (vfat, exfat or SMB without them) it fails with `HOST_UNSUPPORTED` rather than risk a replacement. `dir_create` needs `create` and fails with `HOST_FS_EXISTS` if anything is there; the content is complete before the name appears. `dir_make` needs `create`; `dir_remove` needs `write` and removes only a regular file; `dir_remove_dir(d, rel)` needs `write` and removes only an empty directory (one that is not empty fails with `HOST_FS_EXISTS`, anything else with `HOST_FS_NOT_REGULAR`), never recursively, so a program can leave a `host_temp_directory()` empty for `host_close` to remove. `data` is fixed text (a literal, a `const string`, or a join of those) or `Bytes` (SINK-TYPES-V0.1 decision S2: no format-agnostic write of computed text, CWE-434). `Bytes` is written only by the writer of its maker's format, never by `dir_write` or `dir_create` (CWE-434): `dir_write_png` (`.png`, Shroud's `png_write`), `dir_write_bin` (`.bin`, `.elf`), `dir_write_asm` (`.s`), `dir_write_cap` (`.cap`, the formatter), `dir_write_exec` (a name with no `.`: an executable), or `arg_write(i, data)`, which writes the file the operator named as command-line argument `i` (beneath its directory, never through a link; `main` or a test only) for the compiler's executables and symbol maps. `arg_write_c(i, data)` writes `CSource` the same way, to a name whose last extension is `.c` or `.h` (the operator chose the rest: `capstanc -o out.gen.c`). Ignoring the result is warning CWE-252 |
| `dir_write_html(d, rel, data)`, `dir_write_log(d, rel, data)`, `dir_write_csv(d, rel, data)`, `dir_write_json(d, rel, data)`, `dir_write_c(d, rel, data)`, `dir_write_png`, `dir_write_bin`, `dir_write_asm`, `dir_write_cap`, `dir_write_exec(d, rel, data)`, `arg_write(i, data)`, `arg_write_c(i, data)` → `int` | `dir_write` for a file whose format the program declares: `data` must be `Html` (a typed fragment only as a whole document), `LogText`, `CsvText`, `JsonText` or `CSource` respectively, and the last name of `rel` must hold exactly one `.`, followed by ASCII that is, without ASCII case, that format's extension (so not `x.php.png`, `a.html.xyz`, or a look-alike such as `a.jſ` or `x.ｈｔｍｌ`): `.html` or `.htm`, `.log` or `.txt`, `.csv`, `.json`, `.c` or `.h` (decision S2: whoever chooses a file's name cannot also choose how the program's text is read, CWE-434). A name that is fixed text and does not fit is refused at compile time; a validated one at run time with `HOST_FS_FORMAT_MISMATCH` (-25), and nothing is written. `dir_write` and `dir_create` refuse context-encoded text (CWE-116), a computed `string` (CWE-434: `escape_c()` of input written as `evil.html` is a script), `Tainted` (CWE-20), a `Secret` (CWE-532) and password-named data (CWE-256). `dir_write_c` and `arg_write_c` write C, which only the compiler's privileged modules may do (CWE-94; see "The compiler's privileged modules"). The binary writers take `FileBytes`, never `Bytes` |
| `dir_error(d)` → `int` | the error of `d`'s last failed operation (0 if it succeeded), or `HOST_INVALID_CAPABILITY` (-2) once `d` or a Directory it came from is closed. Errors: -1 invalid argument, -2 closed, -8 over a limit, -15 unsupported, -16 platform failure, -20 denied (rights, or a refused symlink or crossing), -21 not found, -22 exists, -23 not a regular file (or a directory where a file is meant, or anything but a directory for `dir_remove_dir`), -24 a name the file system would match under another spelling (the exact-name rule), -25 a typed write to a name of another format (`HOST_FS_FORMAT_MISMATCH`, S2). Errors never carry a path or the system's message (CWE-209) |
| `net_address("text")` → `NetAddress` | `text` must be a string literal: `[` RFC 5952 canonical IPv6 `]:` port, or in a `--net-ipv4` build a strict dotted quad `:` port (no leading zeros, short, octal, hexadecimal or integer forms); the port is 1..65535 in decimal with no sign or leading zero. Checked at compile time (CWE-918): text that is not canonical, a computed or `const` argument, and an address in no class (unspecified, link-local including `169.254.0.0/16`, multicast, documentation, IPv4 embedded in IPv6, and the metadata and credential endpoints `fd00:ec2::254`, `fd00:ec2::23`, `fd20:ce::254`, `100.100.100.200` and `168.63.129.16`) are refused. Callable anywhere; it confers no authority |
| `host_arg_address(i)` → `NetAddress?` | the operator's choice of peer: command-line argument `i` (0 is the first after the program's name, at most 64 bytes), read by the runtime and parsed with the grammar of `net_address`. Callable only in `main` or a test (CWE-250); `none` if there is no such argument, it is not an address in a class, or the process is set-user-ID or set-group-ID. Each call is reported as `warning[AUDIT]` in every build, which `--release` does not make an error. `net_pick(table, key)` (`lib/net/address.cap`) chooses among `NetChoice{key, address}` entries by a `Tainted` key |
| `host_tcp(a, max_bytes, max_live, "reach")` → `TcpAuthority?`, `host_udp(...)` → `UdpAuthority?`; `host_tcp4`, `host_udp4` in a `--net-ipv4` build | network-authority issuers ([NETWORK-CLIENT-V0.1.md](proposals/NETWORK-CLIENT-V0.1.md)), callable only in `main` or a test (CWE-250). `a` is a `NetAddress`, IPv6 for `host_tcp`/`host_udp` and IPv4 for the `4` forms; `reach` must be the literal `"public"`, `"private"` or `"loopback"` (CWE-918), and the address's class must equal it. A literal address of the wrong family or class is a compile-time error; otherwise `none`, as for a budget out of range (`max_bytes` 1..2^40, `max_live` 1..64) |
| `clock_now_ms(clock)` → `int`, `host_close(handle)` | monotonic milliseconds (a regression poisons the clock); `host_close` releases any host handle exactly once (and its shared-memory reservation); later operations give `HOST_INVALID_CAPABILITY` (-2). Error codes are in `lib/shroud/host_errors.cap` |

In v0.1, `sql_query` and `run` are demonstration sinks: they print what they would execute.

### Decoded numbers in the standard library (not yet stable)

Every number a `lib/std` decoder computes from input is labelled (decision 19): `text_find`,
`text_count`, `utf8_count`, `utf8_error_offset`, `utf8_floor_boundary` and the code points of
`utf8_decode_scalars` are `Tainted int` (or lists of them), `text_starts_with`, `text_ends_with`,
`text_ascii_eq_ignore_case`, `text_contains` and `utf8_is_valid` are `Tainted bool`, `num_parse_*`
give `Tainted int?`, `text_byte(t, i)` is a `Tainted int` (-1 outside the text), `text_part(t, from, to)`
is `Tainted` with its positions clamped to the text, and `regex_budget`, the step counts and the spans of a match are
`Tainted int`. `utf8_encode` takes a `List<Tainted int>`. Functions over trusted text (`*_text`)
are unchanged.

### Regular expressions (`std/regex`, not yet stable)

`lib/std/regex.cap` ([REGEX-V0.1.md](proposals/REGEX-V0.1.md)) matches in linear time; there is no
other regular-expression engine (CWE-1333).

- `regex_compile(const string pattern)` → `Regex?`: the pattern is a constant parameter, so it is
  program text (`error[CAP-CONST]` otherwise); `none` if it is malformed, uses an unsupported
  construct or exceeds a bound, and `regex_error(pattern)` gives the reason (`REGEX_ERR_…`).
  `Regex` is opaque.
- `regex_match(re, input, max_steps)` matches the whole input; `regex_search(re, input, max_steps)`
  finds the leftmost-first match anywhere. Both take `Tainted` and return a `RegexMatch` with
  `status()` (`REGEX_MATCHED`, `REGEX_NO_MATCH`, `REGEX_OVER_BUDGET`, `REGEX_BAD_UTF8`),
  `matched()`, `refused()`, `steps()`, `start(k)`, `end(k)` (byte offsets as `Tainted int`, since positions in input are input (decision 19); -1 if group `k` took no
  part) and `group(k)` → `Tainted?`. `regex_budget(re, n)` is a step budget that always suffices
  for `n` bytes; steps count all the work, including the working memory a match allocates and
  every capture slot it copies.
- Matching is a Pike VM over a Thompson NFA: at most `regex_budget` steps, O(|pattern| × |input|),
  and memory bounded by the compiled pattern, never by backtracking. So backreferences,
  lookahead, lookbehind, atomic groups and possessive quantifiers are refused, as are named groups,
  inline flags, `\b` and other anchor escapes, `\p{…}` and `\u`.
- Syntax: literals, `.`, classes `[…]` and `[^…]` over code points, `\d \w \s` and their
  complements (ASCII), `\n \t \r \f \v \xHH`, an escaped ASCII punctuation character, `^` and `$`
  (start and end of the input only), `(…)`, `(?:…)`, `|`, `* + ? {m} {m,} {m,n}` and their lazy
  forms. An unescaped `]` or `}` outside a class, or `[` inside one, is malformed.
- Bounds: `REGEX_MAX_PATTERN` (4,096 bytes), `REGEX_MAX_DEPTH` (32 nested groups),
  `REGEX_MAX_REPEAT` (1,000), `REGEX_MAX_STATES` (4,096 NFA instructions after counted repetition
  is expanded), `REGEX_MAX_GROUPS` (16).
- Patterns and inputs are UTF-8 and are matched by code point; an input that is not valid UTF-8
  is refused as a whole. Captures are slices of the input and stay `Tainted`.
- Whether an input matches never differs from Python's `re`, but captures and search spans can
  where an unbounded repetition's body matches the empty string: such an iteration is never taken
  (`(a*)*` on `aa` captures `0..2`, Python `2..2`). See the design note, §6.

### Ordering and collections (`std/core`, `std/collections`, not yet stable)

`lib/std/core.cap` declares `Result<T, E>` and `Ordered<T>` (`bool less(T self, T other)`, which
must be a strict weak order), with impls for `int` (numeric order) and for `string` and `Tainted`
(bytewise lexicographic, a proper prefix first). `lib/std/collections.cap` (STDLIB-V06-PLAN P3)
builds on it. Every operation's cost is bounded whatever the input (CWE-407), and every container
has a capacity fixed when it is made, at most `COLL_MAX_CAPACITY` (2^24) (CWE-400/770).
Operations that can fail or find nothing return an enum or an optional, never a `bool` or `-1`,
so discarding the result is `error[CWE-252]` and "absent" cannot be used as an index.

- `coll_sort(xs)`: a stable bottom-up merge sort in place, at most n·⌈log2 n⌉ comparisons and n
  extra slots. `coll_is_sorted(xs)` → `bool`.
- On sorted lists: `coll_lower_bound(xs, v)` → `int`, the first index whose element is not less
  than `v`, or `xs.len()` (an insertion point, always valid); `coll_find_sorted(xs, v)` → `int?`,
  the index of the first element equivalent to `v`, or `none`; `coll_dedup_sorted(xs)` →
  `List<T>?`, a new list keeping the first of each run of equivalent elements, or `none` if `xs`
  is not sorted (some element is less than the one before it), so unsorted input is refused rather
  than returned with its duplicates. `coll_is_sorted`, `coll_lower_bound` and `coll_find_sorted`
  do not check that their input is sorted; on unsorted input their answers are meaningless but in
  bounds. For membership and uniqueness checks on untrusted data, use a `Set`.
- `coll_set_new<T>(capacity)` → `Set<T>?` (`none` outside 1..`COLL_MAX_CAPACITY`): an AVL tree.
  `add(v)` → `SetAdd` (`Added`, `Present`, `Full`), `remove(v)` → `SetRemove` (`Removed`,
  `Absent`), `has(v)` → `bool`, `size()`, and `items()` (ascending). `add`, `remove` and `has`
  are O(log n), `size()` O(1), and `items()` and `valid()` O(n). `valid()` checks the stored heights and balance, that `items()` is strictly
  increasing, and that 0 ≤ count ≤ capacity with count equal to the number of nodes.
- `coll_queue_new<T>(capacity)` → `Queue<T>?`: a FIFO made of two stacks. `push(v)` →
  `QueuePush` (`Pushed`, `Full`) in O(1); `pop()` → `T?` in amortised O(1), though a single pop
  may move up to `capacity` elements; `size()`. Its backing storage can reach 2 × capacity slots.
  Elements cannot be optional (`coll_queue_new<int?>` is refused, at present with an error that
  points into the library).
- With an order that is not a strict weak order (a stateful or random `less`, or a key changed
  after it was added to a set), results such as membership and the order of `items()` are wrong,
  but every index is still checked, a set's height and balance depend only on its shape, and its
  count changes exactly when a node is physically added or detached (removal takes a two-child
  node's successor by shape, with no comparisons), so it always equals the number of nodes and
  stays within 0..capacity.


## Hash and password schemes

Each language version fixes two tables of schemes. Both backends compile the hash and
password builtins to calls into Seachest, Capstan's cryptographic module
(`lib/seachest/builtins.cap`, which the compiler adds to every program that calls them,
from a built-in copy if the program does not load Seachest itself). Seachest and stage 0
hold identical copies of the tables. Every call runs the known-answer self-tests of the
algorithms it uses, and stops the program if one fails.
Every entry has one of three states:

| State | New hashes | Verifies | `needs_rehash` |
|---|---|---|---|
| **current** (exactly one, listed first) | yes | yes | false |
| **deprecated** | no | yes | true |
| **removed** | no | never | true |

| Table | Entries |
|---|---|
| hash schemes | `sha256` (current) |
| password schemes | `pbkdf2-sha256$600000` (current) |

- `hash()` and `hash_password()` always use the current entry. A record names its
  scheme: `cap1$<scheme>$<digest>`, or `cap1$<scheme>$<salt>$<key>` for passwords
  (16-byte salt and 32-byte key, lowercase hexadecimal).
- `hash_verify()` and `verify_password()` accept a record only if its scheme is
  **exactly** a current or deprecated entry. The cost comes from the table, never
  from the record, so a stored or attacker-supplied record can neither lower the
  cost (downgrade) nor raise it (CWE-400). Removed schemes, unknown algorithms,
  costs not in the table and malformed records never verify.
- **Every password scheme is salted.** Each record carries exactly 16 bytes of salt,
  drawn fresh for every call by `hash_password()` from Seachest's HMAC_DRBG, seeded from
  the operating system's generator through the SP 800-90B health tests. The salt is never supplied by the caller, fixed
  or empty, so hashing the same password twice gives different records. A record
  whose salt is missing, shorter or longer never verifies. No unsalted or fast-hash
  scheme (such as plain `sha256`) may ever enter the password table; `hash()` is
  integrity hashing and is rejected for passwords (CWE-916).
- `needs_rehash(h)` is true for every record that is not well formed under the current
  password scheme. The intended use: after a successful `verify_password`, if
  `needs_rehash` holds, store `hash_password()` of the same password.
- **Upgrading.** A language version that strengthens a scheme adds the new entry as
  current and marks the old one deprecated. Existing records keep verifying, report
  `needs_rehash`, and are re-hashed at the next successful sign-in, with no change
  to user code. A later version may mark the deprecated entry removed; records
  still using it then never verify, and their users must reset their password. A
  scheme becomes current only if it is at least as strong as the one it succeeds.
  It is removed once it is weaker than current guidance. A deprecated entry must
  itself still meet the floor for its algorithm (600,000 PBKDF2-SHA256 iterations
  today).
- A table whose first entry is not current, with more than one current entry, or
  with a malformed entry stops the program (CWE-1188); it is a runtime defect.
- Every entry's cost is bounded (PBKDF2 at most 600,000 iterations per output block
  today), and the key comparison is constant-time for equal-length operands.

## Secret comparison

`secret_eq(secret, other)` avoids content-dependent early exit for equal-length
operands. It is **not length-hiding**: the comparison work depends on the operand
lengths, and a length mismatch is observable. Treat both lengths as public. Do not
use this API where a secret's length is itself confidential or where an attacker can
use timing to discover it. In particular, do not use it as a variable-length password
verifier; use `hash_password()` and `verify_password()` for passwords. A future
length-hiding API would require a fixed public representation/bound and separate
implementation and verification evidence. The current runtime/C compiler is not
claimed to provide that property.

## Authorisation

- `policy P(params) { ... }` returns `bool` and must return on every path.
- **A policy decides; it does not act.** `authorize` runs a policy before any grant exists, and
  each protected call runs it again, so through every function, method and policy it reaches a
  policy may call only reading builtins and pure computation (the list a route's loader may
  use, below), may not assign to a field or element, may not call a collection method that
  changes the collection, and may not call a protected function: `error[CWE-862]` at the policy.
  Locals may be assigned. All a policy gives back is its `bool`, so it cannot change, print or
  copy out what it was asked about, a `sensitive` struct included, while refusing.
- `authorize P(args)` evaluates the policy and returns `Grant<P>?`.
- **Only `authorize` evaluates a policy** (David's decision 4 of 14 December 2026, as corrected
  the same day: the existing rule, clarified, not widened; `error[CWE-862]`). A policy reads what
  it is asked about, sensitive fields included, and answers with a `bool`, so code that could ask
  it again and again would learn what it reads a bit at a time. Nothing calls a policy: not
  `main`, a test (which evaluates one only with `authorize`, `assert_denied` and
  `assert_granted`), a function, a method, an instance of a generic, an interface method reached
  through a bound, a constant's initialiser, a route's loader, a closure, or another policy,
  public or not, in the same file or another (an exported policy is no more callable; another
  file's private one cannot be named at all, `CAP-PRIVATE`). A condition two policies share goes
  in a helper function both call. A policy is never a value: no named function converts to a
  function value, and naming a policy anywhere but in `authorize`, the two assertions,
  `protected(...)` or a route is `error[CWE-862]` ("policy 'P' is not a value"), in a policy too.
  The evaluations the compiler generates are the only others: the router's, after the loader, and
  each protected call's re-check (below). Stage 0, which has no checker, refuses the same calls
  and values before generating anything. The CCAM validator has the same rule (#1132).
- A `Grant<P>` can only come from `authorize`. It can't be constructed, stored in
  a field, collection or constant, or returned from a function.
- `protected(P)` functions must take `Grant<P>` as their first parameter. Only
  protected functions may take grants, and calling one without a grant is CWE-862.
- Each call to a protected function evaluates the policy again on the arguments it was
  authorised with; if it no longer holds (an owner changed, say), the program stops with CWE-367.
- A grant is bound to the values it was issued for, by policy-argument position (the role).
  Structs and collections are bound by identity; strings by content; scalar values by value,
  and enums by tag plus the values of the active variant's fields. Passing a different argument in a policy role stops with CWE-639. A protected
  function parameters must be represented in the policy; extra unbound parameters are rejected.
  For repeated types, it must accept all policy parameters of that type or none, keeping roles
  unambiguous.
- Policy analysis:
  - `return true;` without `public` is an error (CWE-862).
  - A policy must be able to refuse (CWE-863). Whether it can is undecidable in general, so the
    guarantee is a witness, not an analysis of the policy's text: **every build (`check`,
    `build`, `test` and `native`, with or without `--release`, and the language server) is
    refused unless, for every non-public policy, the compiler has itself evaluated at least one
    `assert_denied P(...)` of the program's tests and found the request denied**, and no
    `assert_denied` it evaluated was found granted (David's decision of 10 December 2026: a
    policy that can never refuse is an error in every build). One request refused is exactly
    "this policy can refuse". The compiler runs each test's
    statements in order, up to the first assertion that fails or statement it cannot evaluate.
    It evaluates `int`, `bool` and string literals and constants; struct, enum, optional and
    list values; fields, indexing, `len` and `push`; `+ - * / %` where the result cannot stop
    the program; comparisons, `!`, `&&`, `||`; locals and assignment; `if`, `if (let ...)`,
    `while`, `for`, `match`, `return`, `break`, `continue`; calls to the program's own
    unprotected functions and methods; `authorize`; and the two policy assertions, within
    200,000 steps a test and 48 nested calls. It does not evaluate builtins, maps, string
    operations other than `==`, `!=` and `len`, or function values. An `assert_denied` it could
    not evaluate is not a witness: not being able to tell is never acceptance. An assignment
    is evaluated in the order of generated code: the target's receiver, then for `+=` and `-=`
    the old value, then the right-hand side. Constants are evaluated only once the program has
    passed the rule that no initialiser reads a constant before it has a value (CWE-457), so
    the compiler and the program give every constant the same value. Only tests that contain a
    policy assertion are evaluated. The findings are errors (`this assert_denied fails`,
    `policy 'P' is not shown to refuse a request`, `policy 'P' has no test showing a request
    being denied`).
  - A policy that has no such witness is, in every build, also run by the same evaluator on
    symbolic arguments, once for every outcome of the comparisons it makes on them, and is an
    error (CWE-863, `grants every request whatever its arguments`) if every outcome returns
    `true`. Two operands are one variable: equal or not, and for ints less, equal or greater,
    so `a <= b || b <= a` and `a == b || a < b || a > b` cover every case. A value compared
    with itself is equal (`x + 0`, `x - 0` and `x * 1` are `x`); any other `bool` that depends
    on the arguments is a variable of its own; constants, locals, assignments, loops (64 turns)
    and calls to the program's own functions are simply evaluated, so `u.id == u.id ||
    d.owner == d.owner`, `a < b || b <= a`, a `const bool` that is true and a function that
    only returns true are all seen. An int at a constant offset (`x + 1`, `x - 2`) is that value
    moved, so `x + 1 > x` is decided too, and whether a symbolic map holds a key is a `bool` of
    its own. This analysis only ever refuses: a policy it cannot decide is left to the witness.
    Its budget is 65,536 outcomes and 250,000 steps (starting an outcome costs 32 of them, so
    the budget bounds the time, about 0.1 s), and a policy over the budget is an error in every
    build (`too complex to show it can refuse`): running out of budget is never acceptance. Both
    steps run only on a program with no other errors.
  - All of this evaluation (the tests, the symbolic runs and the access clauses below) shares
    one budget of 5,000,000 steps per compilation, so that many policies cannot add up to an
    unbounded compile time or an unresponsive language server. Once it is spent nothing more is
    evaluated, and every policy and access clause not yet shown to refuse is an error.
  - A `public policy` grants every request (David's decisions of 10 December 2026). It is
    allowed only on routes: it must be named by a `route ... public policy`, and naming it in
    `authorize`, `assert_denied`, `assert_granted` or `protected(...)` is an error (CWE-862), as
    is a public policy no route names. It is refused in a release build (CWE-862),
    and it always gets an audit note (`warning[AUDIT]`, which `--strict` does not make an
    error).
  - Nothing requires that a policy can grant: one that always refuses fails safe.
  - `Tainted` parameters are an error (CWE-807).
  - An ignored parameter is a warning (CWE-639).
  - Comparing against a string literal is a warning (CAP-ROLE).
- `route GET "/doc/{id}" policy CanView load load_view handle view;` declares a route (C1,
  [ROUTES-C1](architecture/ROUTES-C1.md)). The router calls the loader on the request, evaluates
  the policy on the loader's result and, if it holds, calls the handler with the grant; the
  application never writes that `authorize`. So a route without an access check cannot be
  written (CWE-862). The loader and handler are named, not called, but they run, so the module
  boundary applies to them as to a call: a private function of another file (CAP-PRIVATE), a
  function internal to Seachest (CWE-284) and a Seachest test service (CWE-489) are refused there:
  - the method is `GET`, `POST`, `PUT`, `PATCH` or `DELETE`. The pattern is `/` or `/` followed by
    segments, each either a parameter `{name}` filling the whole segment (each name once) or
    static text. Patterns match the normalised request path, so `.` and `..` segments, empty
    segments, a trailing `/`, `%`, `?`, `#`, spaces, non-ASCII text, escapes and backslashes are
    refused;
  - no two routes of one method may match the same path: routes that differ only in parameter
    names (`/doc/{id}`, `/doc/{x}`) or in letter case (`/Doc`, `/doc`), and a static route under a
    parameter route (`/doc/new`, `/doc/{id}`), are refused, so one route's policy can never shadow
    another's;
  - the loader is an unprotected function taking one parameter, the request (the same type for
    every route), and returning `X?`, where `X` is a struct whose fields are the policy's
    parameter types in order. It runs before the policy is evaluated, and the policy before the
    access decision, so neither may act on the world or change state that outlives the request:
    through every function and method they reach, they may call only builtins that read or compute
    (an allow-list: the `escape_*` and `validate_*` functions, hashing and password
    verification, `clock_now_ms` and pure conversions) and only the reading methods of built-in
    collections (`len`, `at`, `get`, `has`, `keys`, `slice`), may not assign to a field or element,
    and are followed through `authorize` into the policies they evaluate;
  - the handler is `protected(P)` for the route's policy `P` and takes `Grant<P>` and then `P`'s
    parameters; every handler returns the same type;
  - `route ... public policy P ...` requires `P` to be a `public policy`, and its handler is
    unprotected and takes `P`'s parameters; a public policy on a route not marked public is an
    error, so a route's openness is always visible where it is declared (R1: every entry point
    names a policy or says `public`;
    [PROTECTED-BY-DEFAULT](architecture/PROTECTED-BY-DEFAULT.md)).
- **Behind a public route** (R2, R3 and input labels; CWE-306 and CWE-862). A public route's handler
  and loader run for anyone, without authentication, so through every function, method and policy
  body they reach (`authorize` is followed into the policy):
  - **R2, no critical effect without a grant (CWE-306).** They may call only builtins on an
    allow-list of those safe without authentication: pure computation, reads, and output to the
    program's own log. A builtin added later is refused until it is classified. Anything else,
    such as `dir_write`, `run` or `sql_query`, is reachable only inside a protected function whose
    policy is not public; a grant of a public policy costs nothing, so such a function is walked into
    like any other. A constant that is not a plain value is usable only through field reads,
    indexing and read-only methods that end in a plain value, so no field, alias, parameter, return
    value or method can change state that outlives the request: copy the fields you need into
    locals. The loader meets the same rule, so it cannot hand the handler a reference to a constant.
    The error is `error[CWE-306]`.
  - **R3, data protected by default (CWE-862).** The fields of a struct can be read or changed only
    under a grant unless it is a `public struct`, and a `match` on an enum that carries values reads
    its payload and variant only under a grant unless it is a `public enum` (in a loader, the
    request's own type is exempt). A public handler may return only public structs and public enums,
    looked for through optionals, collections, enum payloads and public structs' fields. The walk
    follows helpers, methods, constant initialisers and protected functions with a public policy; it
    does not follow policies, and it stops at a protected function behind any other policy, which
    holds a real grant.
  - **Input labels (D1, CWE-862).** Every value from outside the program carries a label: the
    current public request's own data, or everything else from outside (files, standard input,
    command-line arguments, the display, secrets and every `Tainted` value). Values the program
    writes itself carry none, and combining values takes the union. A public struct or public enum,
    and everything it reaches, holds no labelled value (L1), and what a public route's handler
    returns carries no label (L2), except that the request's own data may go back to that requester
    (echo, David's decision of 7 December). The analysis is whole-program and alias-aware (points-to
    sets over allocation sites, field by field, with summaries for collections), counts implicit
    flows (a branch on labelled data labels what it encloses, and the whole function if the branch
    can leave early; a function called under such a branch labels its heap writes), runs only for
    programs with a public type or route, and refuses to compile if it does not reach a fixpoint
    within 200 rounds. Between actors it follows messages, answers and refusals, the answers of
    `start_` functions that bring something in, and what an actor can learn from whether it was asked,
    started, refused or stopped.

  Protected handlers already hold a grant, and code reached only from `main` or a test is not
  affected (assumption A1: the operating system authenticates the user who runs `main`).
  The dispatch itself comes with the HTTP server (Topsail); until then routes are checked only.
- Every non-public policy needs a test containing `assert_denied P(...)`. Without one it is an
  error (CAP-TEST) in every build. The compiler also evaluates the denial tests and needs one
  that it finds denied (see "Policy analysis" above), so a test that exists but would fail, or
  that never reaches its `assert_denied`, does not satisfy the rule.
- `access S (User u, S d) { read: cond; write: cond; delete: cond; }` states who may act on the
  `sensitive` struct `S` ([AUTHORISATION-SPECS](architecture/AUTHORISATION-SPECS.md)). Each
  condition is in a small logic (comparisons, `&&`, `||`, `!`, `has()` on a `Map` field, fields
  of the two parameters, literals and enum values, and adding or subtracting a literal) and must
  be able to refuse, in every build (CWE-863). An access block has no tests, so the compiler
  finds the witness itself: it runs the condition on symbolic arguments for every outcome of its
  comparisons, and for an outcome that refuses it constructs a request with those outcomes (ints
  that satisfy the comparisons' difference constraints, strings and enums from their
  equalities, with an enum taking a variant without a payload, and map entries as chosen) and
  evaluates the condition on it concretely. A refusal there is the witness. A condition true in
  every outcome (`true`, `w.name == w.name`, `x == y || x != y`, `d.level + 1 > d.level`) is
  refused as granting every request; one whose refusing outcomes describe no request (`a < b ||
  b < c || c <= a`, or naming every variant of an enum) is refused as not shown to refuse; and
  so is one over the budget. A literal `true` has no meaning of its own: a struct anyone may
  read, write or delete is not sensitive.

## Memory and limits

- Memory is managed by a garbage collector; there is no way to free memory manually.
  `CAPSTAN_GC_STATS=1` prints collector statistics on exit; `CAPSTAN_GC_STRESS=N` collects every N allocations (for testing).
  Collection is generational on both backends (docs/architecture/GENERATIONAL-GC.md): `CAPSTAN_GC_GEN=0` makes every
  collection full, and `CAPSTAN_GC_GEN_VERIFY=1` checks every minor collection against a full one (for testing).
  `CAPSTAN_GC_VERIFY=1` (both backends, for testing) quarantines every freed block: it is never reused,
  it is filled with a pattern, and the program stops with CWE-416 if a quarantined block changes (a write
  after free); the test suite runs the program corpus and the compiler with it.
- Runaway recursion stops the program with CWE-674 rather than crashing. This holds when the recursive call is
  the last thing a function does, at every optimisation level of the C compiler: the runtime header keeps every
  call in generated code a real call (`-fno-optimize-sibling-calls` for gcc, `disable_tail_calls` for clang), so the
  recursion reaches the stack guard instead of becoming an endless loop.
- Whatever stops a program (a `return` from `main`, `exit()`, a failed run-time check, the heap limit, running out
  of memory, or the CWE-674 stop above), everything it printed before is written to standard output first. Both
  runtimes keep printed text in their own 64 KiB buffer and write it out with `write` alone on every such path.
- The heap is limited by `CAPSTAN_MAX_HEAP` (bytes, with K/M/G suffixes; default three quarters of
  physical memory). Exceeding it stops the program with CWE-400 (status 101). The limit counts what the program
  allocates, not the runtime's own buffers: a program that allocates nothing runs under a limit of one byte.
  (The C runtime counts whole 4 KiB pages, the native runtime bytes, so just below a limit of a few pages one
  may stop where the other does not.)
- Running out of memory for a physical reason (the operating system refuses memory or address space before the
  limit is reached, for example under `ulimit -v`) stops the program with `capstan: out of memory` and status
  102. It is never reported as the limit being exceeded, on either runtime.
- **ASLR and DEP are mandatory** (decisions 4 and 5 of 15 December 2026). Every program, and every program
  of the toolchain, checks its own process before `main`, before its constants are initialised, and
  refuses to run unless address-space layout randomisation and data execution prevention both hold. It
  then writes `capstan: refusing to run: <reason> [ASLR and DEP are mandatory: ...]` to standard error and
  exits with status 104, having run none of the program. It refuses when:
  - ASLR is off: on Linux, the process's personality has `ADDR_NO_RANDOMIZE` (`setarch -R`, a debugger)
    or any flag outside an allow-list of those that leave memory alone (`setarch -L`, `-Z`, `-3` and `-B`
    are refused),
    `/proc/sys/kernel/randomize_va_space` is anything but 2 (full randomisation, decision 6 of 15
    December 2026: at 1 the heap is not randomised apart from the executable, and 1 and 0 are refused), or the executable is not position-independent (`ET_EXEC`, or loaded at its link
    address); on macOS, the executable lacks `MH_PIE` or was not slid (lldb, `_POSIX_SPAWN_DISABLE_ASLR`);
  - any memory is both writable and executable: on Linux, any line of `/proc/self/maps`, an executable
    stack, or the personality's `READ_IMPLIES_EXEC`; on macOS, any region of the address space
    (`mach_vm_region_recurse`, submaps included);
  - any loaded object lacks DEP: the executable, the dynamic loader or any library (`LD_PRELOAD` and
    `DYLD_INSERT_LIBRARIES` included) with a segment that is (or, on macOS, may become) both writable and
    executable, or that asks for an executable stack (`PT_GNU_STACK` with `PF_X`, or none at all;
    `MH_ALLOW_STACK_EXECUTION`). This is how no library without DEP is ever called (decision 5): the
    libraries a program is linked against now (the C library and the loader) are checked every time it
    starts;
  - a library could have run before the check: on Linux, the executable has a `PT_INTERP` (a dynamic
    loader started it) or a `DT_NEEDED`, so a program linked dynamically, as a C compiler links by
    default or as AddressSanitizer needs, is refused, `LD_PRELOAD` or not; on macOS, the kernel does
    not report the hardened runtime for the process (`csops`, `CS_RUNTIME`), or an image other than
    dyld is loaded that is not in the dyld shared cache.
  What cannot be established is refused too (an unreadable `/proc`, an unknown system): the check fails
  closed. Every refusal ends by saying how to fix the environment (decision 12), for example "under gdb,
  `set disable-randomization off`", "`sysctl -w kernel.randomize_va_space=2`" or "unset `LD_PRELOAD`";
  there is no option or variable that turns a check off.
  Nothing runs before the check (decision 9). On Linux `bin/capstan` (and the Makefile, for the toolchain)
  builds every program static-pie against musl (`musl-gcc`, or the compiler named in `CAPSTAN_MUSL_CC`;
  Debian and Ubuntu: `apt-get install musl-tools`) with `-fPIE -static-pie -Wl,-z,noexecstack -Wl,-z,relro
  -Wl,-z,now` and `_FORTIFY_SOURCE=3`, which musl lacks and which the vendored fortify-headers
  (`third_party/fortify-headers`, Alpine's, pinned in its `VENDORED.json`) supply: there is no dynamic loader and no library, so `LD_PRELOAD` and `LD_AUDIT` have nothing to act
  on, and the check is the program's first constructor (`CAP_PROGRAM_ENTRY`, priority 101, which every C
  file the compiler generates has; musl runs no `DT_PREINIT_ARRAY` in a static executable and has no
  IFUNC). musl's static start-up does not make the relocation data (`PT_GNU_RELRO`) read-only: the check
  does, first, and refuses to run if it is still writable. Every link goes through one script,
  `tools/capstan-cc`, which the driver, the Makefile and the test suite all use. On macOS every program is PIE and signed with the hardened runtime
  (`codesign -s - -o runtime`), under which dyld ignores `DYLD_INSERT_LIBRARIES`. After linking, the
  driver checks the executable (`tools/aslr_dep_check.py`): on Linux static-pie (`ET_DYN`, `DF_1_PIE`, no
  `PT_INTERP`, no `DT_NEEDED`), on macOS `MH_PIE` and the hardened-runtime flag, and on both a
  non-executable stack and no segment both writable and executable; otherwise no executable is produced
  and nothing is run. Generated C compiled outside the driver is checked the same way when it starts, so
  it runs only if it was linked as `tools/capstan-cc` links it: the test suite runs Capstan programs under
  UndefinedBehaviorSanitizer in trap mode, which needs no library, and not under AddressSanitizer. It is in `runtime/capstan_platform.h` (the C
  runtime); the native runtime makes the same check (docs/NATIVE-BACKEND.md, "ASLR and DEP"), but its
  executables are not yet position-independent (spec Annex E.1.2). The CCAM routes (`capstan native`
  without `--x64`, through the assembler, and `--direct`) start with the same check
  (`runtime/capstan_startup_x64.s`, decision 17): the driver links it as the entry point of the
  first and appends it to the second, and refuses any CCAM executable whose entry point is not it. The language
  has no foreign-function interface and neither runtime loads a library after start-up (no `dlopen`); any
  facility that later loads or calls a library must refuse one without DEP in the same way. Programs that
  need writable and executable memory to observe a program, such as valgrind, cannot run Capstan programs.
- Secrets are kept in their own memory and zeroed when collected (CWE-244).
- String literals in known credential formats (payment, cloud, source-hosting and chat tokens, private keys) are rejected (CWE-798).
  Comments are scanned too: a line or block comment holding a word of 12–256 bytes in one of those
  formats, or a private key's armour (`-----BEGIN … PRIVATE KEY`), is `error[CWE-615]`; remove it,
  and treat the credential as exposed.
- Source nesting (expressions, statements, operator chains) is limited to 1,000 levels;
  deeper input is a compile error (CWE-674).
- After a syntax error the compiler resumes at the next statement or declaration, so one run
  reports every independent syntax error; it stops after 50 (CWE-400). Nesting that is too deep
  ends parsing at once.
- A program stopped by a runtime check exits with code 101.
  A failed `assert()` (and a failed `assert_denied` or `assert_granted`) is such a stop and
  reports CWE-617, in the C backend, the native backend and stage 0.
- The status a program reports, from `exit(code)` or as the `int` that `main` returns, is in 0..255
  and reaches the environment unchanged. Any other value is a failed run-time check, CWE-681 (status
  101), with the message `exit status outside 0..255` for `exit()` (at the call) and `main returned
  an exit status outside 0..255` for `main` (at its declaration), in the C backend, the native
  backend and stage 0: the environment would otherwise see only the low 8 bits, so `exit(256)` would
  report success and `exit(-1)` 255 (decision 3 of 14 December 2026). A status written as a literal
  (possibly negated) outside 0..255, as `exit(256)` or `return -1;` in `main`, is refused when
  compiled with `error[CWE-681]`; a value computed at run time is checked when the program ends.
- The compiler may leave out a check that it proves can never fail (range analysis); this
  never changes what a program does. `--keep-checks` keeps every check.

## Warnings

Warnings are errors under `--strict`. Names starting with `_` are exempt from the unused-variable warning, but not from the error for a local, parameter or binding that holds a call's enum result and is not read on every path ("Ignored results" under "Statements").

| Code | Warning |
|---|---|
| CWE-561 | unreachable statement |
| CWE-563 | local variable never read |
| CWE-570 / CWE-571 | `if` condition is the literal `false` / `true` |
| CWE-1164 | assignment of a value to itself |
| CWE-390 | empty `else` branch (a failure case silently ignored) |
| CWE-546 | comment mentioning a backdoor, or a TODO/FIXME about security |
| CWE-547 | security decision on a magic number (`role == 7`) |
| CWE-617 | `assert()` outside a test |
| CWE-783 | `&&` inside `||` without parentheses |
| CWE-489 | (error in `--release`) a debug switch constant left on |
| CWE-252 | result of `dir_write()` (and the other `dir_` operations that change a file), `stdout_write()`, `tcp_send()`, `udp_send()` or `display_expect_fd()` ignored: these return an `int` status, and ignoring one is a warning. Ignoring a call's `Result`, other enum or optional enum value, in a statement, a variable or a binding, is not a warning but an error in every build ("Ignored results" under "Statements") |
| CWE-639 | policy ignores one of its parameters |
| CAP-ROLE | policy compares against a string literal |
| CAP-TEST | policy without a denial test (an error in every build), or test that asserts nothing |
| CWE-863 | (an error in every build) an `assert_denied` the compiler evaluated and found granted, a policy with no `assert_denied` the compiler evaluated and found denied, or an access clause not shown to refuse |
| AUDIT | a `public policy` (never made an error by `--strict`; refused under `--release`) |

## Compiler modes

```
capstanc check [--strict] [--release] [--sendable] files...
capstanc build -o out.c [--strict] [--release] files...
capstanc test  -o out.c [--strict] files...
```

`--strict` turns every warning into an error (except the audit note of a `public policy`).
`--release` refuses every `public policy` (CWE-862) and debug switches left
on (CWE-489). In every build, with or without `--release`, every non-public policy needs an
`assert_denied` that the compiler has evaluated and found denied, and every access clause a
request the compiler constructed and found refused (CWE-863). The checks are made by `capstanc`
itself for every command, so no artifact, C or native, is written for a program that fails them.
`--keep-checks` emits every run-time check, including those the range analysis proves unnecessary.
`--sendable` (check only) also prints each parameter's and local's sendable class (see
"Concurrency: sendable classification").

## Formatter

```
capstan fmt [--check] files...
```

`capstan fmt` rewrites files in the house style; `--check` lists the files that are not
formatted, changes nothing and exits 1 if there are any. Only whitespace changes:

- four spaces of indentation per open block, plus one level for a line that continues an
  unfinished statement or an open `(`, `[` or struct literal;
- one space around binary operators and after `,` and `;`; none inside brackets, generic
  arguments (`List<int>`), struct literals (`new P{x: 1}`), or around `.`, unary operators,
  postfix `++`/`--` and the optional `?`; a space after `if`, `while`, `for`, `match` and `return`;
- line breaks are kept, runs of blank lines become one, trailing whitespace is removed and
  the file ends with one newline;
- comments are unchanged. A trailing `//` comment keeps at least its gap, and trailing
  comments on consecutive lines are aligned with each other.

Before writing, the formatter scans its output again and requires the same tokens with the
same text; otherwise the file is left unchanged. A file that does not scan (an unterminated
string or comment, an unexpected character) is refused with exit code 2.

## Language server

```
capstan lsp
```

`capstan lsp` is a Language Server Protocol server on standard input and output, for any
editor with an LSP client. It is built from the compiler's own lexer, parser and checker,
so an open file shows exactly the diagnostics `capstanc check` reports for it:

- each diagnostic has the compiler's line, column and message; errors have severity 1 and
  warnings 2; the CWE or CAP code is the diagnostic's `code`, and a CWE code links to
  `https://cwe.mitre.org/data/definitions/N.html` (`codeDescription.href`);
- the range runs from the compiler's column to the end of the word there; a diagnostic
  without a column covers its line. Positions count UTF-16 code units, or bytes if the
  client offers the `utf-8` position encoding;
- a file that declares `main()` gets the `main` checks; one without is checked as a library;
- `import`s are read from documents open in the editor, otherwise from disk when the file
  is inside the workspace root; diagnostics in an imported file are shown on its `import`;
- `initializationOptions` `{"strict": true}`, `{"release": true}` and `{"netIpv4": true}` act as
  `--strict`, `--release` and `--net-ipv4`.

Messages: `initialize`, `initialized`, `shutdown`, `exit` (exit code 0 after `shutdown`,
otherwise 1), `textDocument/didOpen`, `didChange` (full text, or ranges), `didClose`
(clears the file's diagnostics); the server sends `textDocument/publishDiagnostics` and
`window/logMessage`. Errors follow JSON-RPC 2.0: invalid JSON or framing is -32700 with a
null id, an invalid request -32600, an unknown method -32601, invalid parameters -32602,
and a request before `initialize` -32002. Notifications are never answered.

Everything the client sends is untrusted (`Tainted`); the server declares nothing trusted. Its
replies are UTF-8 JSON whose strings all pass through `escape_json()` (decoded `\uXXXX` and
`%XX` escapes are rebuilt with `taint_char()`, so they stay untrusted). Limits (CWE-400): 16 MiB per message (a larger one is
skipped unread and answered with -32600), 4,096-byte header lines, 32 header lines,
JSON nesting of 64 levels, 1,000 open documents and 256 MiB of text in all, 1,000
diagnostics per document, 256 imported files.

## Debugging and profiling

```
capstan debug   (files.cap... | program) [--batch] [--debugger gdb|lldb] [--dry-run] [-- args...]
capstan profile (files.cap... | program) [-o perf.data] [--dry-run] [-- args...]
```

ASLR and DEP are mandatory, and nothing turns the start-up check off (decisions 4, 5 and 12 of
15 December 2026). A program started under a debugger's defaults, which switch address
randomisation off, therefore refuses to run with status 104.

These two commands start a debugger or profiler that **never turns the protections off
itself**. That is all they guarantee:

- The protections are enforced by the program's own start-up check, which is the backstop.
- The settings below are only defaults. A debugger's scripts, or its user, can change them
  again: a hostile `~/.gdbinit` (a `hook-run`) or `~/.lldbinit` (an alias of `run`), for
  example. The program then refuses to run with status 104, and the test suite checks both
  cases.
- Any debugger can step past an in-process check once the program is running, as it can step
  past any other code.

What the commands do:

- **What they run.** Given `.cap` files, they build the program as `capstan build` does, with
  the same compiler, hardening flags and post-link check, adding debugging information. For
  `debug` that is `-Og -g`: it still optimises, so `_FORTIFY_SOURCE` stays in force where the
  driver uses it (macOS; musl ignores it). For
  `profile` it is `-O2 -g -fno-omit-frame-pointer`. Given one executable that is not a `.cap`
  file (from `capstan build -o` or `capstan native --x64 -o`), they run it as it is, once the
  driver's post-link check has passed it. A native-backend image is recognised by its exact
  layout (`tools/native_image.py`) and checked as one. Anything else is checked as a C-backend
  program, so a C program linked `-static -no-pie` is refused before it starts.
- **The launcher.** The program is started through `bin/capstan-launch`, as by `capstan run`, so
  the directories its arguments name are passed already open (`host_arg_directory`,
  `host_arg_parent`).
- **`capstan debug`** starts gdb by default, or lldb on macOS or with `--debugger lldb`.
  - gdb gets `set disable-randomization off` before its init files are read and again after
    them. The launcher is gdb's `exec-wrapper`: gdb takes control when the launcher execs the
    program, in the same process, so the preopened directories stay bound to that process.
  - On macOS a build made by `capstan debug` from `.cap` files, and only such a build, is
    signed with the hardened runtime and the `com.apple.security.get-task-allow` entitlement,
    so that lldb can attach to it (decision 15). `capstan build` never adds that entitlement.
    A ready-built program keeps its own signature. The post-link check
    (`tools/aslr_dep_check.py`) refuses every entitlement in an executable's signature, read
    from both its XML and DER entitlement blobs, because an entitlement can switch a protection
    of the hardened runtime off again (for example
    `com.apple.security.cs.allow-unsigned-executable-memory`). The one exception is
    `get-task-allow`, and only for the debug build.
  - lldb gets `settings set target.disable-aslr false`. lldb has no exec-wrapper, so under lldb
    the directories named by arguments are not passed, and the program gets none: it fails
    closed (accepted by decision 14). The command says so when there are arguments.
  - `--batch` reads no init file (gdb `-nx`, lldb `-x`) and runs the program to the end. It
    prints a backtrace (25 frames) if the program stops on a signal, and exits with the
    program's status, or 128 plus the signal's number.
- **`capstan profile`** runs `perf record -g` (Linux), writing to the `-o` file (default
  `perf.data`), then `perf report`.
  - perf changes nothing about the process: randomisation, DEP and the program's own check are
    as in an ordinary run.
  - If perf records nothing because `perf_event_open` is refused, lower
    `kernel.perf_event_paranoid`; that setting has nothing to do with ASLR or DEP.
  - On other systems the command refuses with status 2 for now. On macOS, use Instruments' Time
    Profiler on a program built with `capstan build -o`.
- **`--dry-run`** prints the exact command line and runs nothing. It compiles nothing either: a
  program to be built from `.cap` files is named `PROGRAM`, after a comment line saying how it
  would be built.
- **Valgrind is not offered.** Its code cache is writable and executable, so it cannot run a
  Capstan program. The nightly benchmark gate uses Capstan's own counters instead.

## Conformance areas

Every area below must be covered by at least one test that declares it with a
`// spec: <area>` line. `tests/spec_coverage.py` enforces this on every test run
and every release, and writes the matrix in [CONFORMANCE.md](CONFORMANCE.md).
When the language gains a feature, add its area here and its tests together.

| Area | Covers |
|---|---|
| `lexical` | comments, literals, escapes, character literals, integer literal range |
| `types.int` | checked 64-bit arithmetic, truncating division, limits |
| `types.bool` | booleans and logical operators |
| `types.string` | immutable byte strings, `len`, `at`, `slice`, concatenation |
| `types.tainted` | untrusted input and where it may flow |
| `types.secret` | secrets and hard-coded credential detection |
| `types.html` | context-typed escaped text (`Html`, `LogText`, `CsvText`, `CSource`) |
| `types.bytes` | `Bytes` and `ByteBuffer`: construction, bounds, the byte range, every refused conversion to text or to a sink, `ByteInt` (no number read from bytes becomes an `int`), and the decoder `text_of_bytes()` |
| `types.optional` | `T?`, `none`, `if (let ...)` |
| `types.path` | `RelPath` and `PathName`: fixed text checked whole, validators, `path_join`, the root issuers, exact names |
| `types.list` | lists, indexing, list operations, packed `List<bool>` |
| `types.map` | insertion-ordered maps and their operations |
| `types.struct` | structs as reference types |
| `types.enum` | enums with and without values |
| `decl.function` | functions, returns, scoping, initialisation |
| `decl.const` | constants and their initialisation order |
| `decl.struct` | struct declarations and complete initialisation |
| `decl.sensitive` | sensitive structs |
| `decl.route` | route declarations: a policy, a loader and a protected handler (C1) |
| `decl.method` | struct methods |
| `decl.lockable` | lockable structs: fields reached only inside `locking`, self-deadlock, `lock_order` |
| `decl.linear` | linear structs: released exactly once on every path, `destroy`; linear enum payloads and fields |
| `decl.import` | modules and import path rules |
| `decl.generic` | generic structs and functions, instantiation and its limits |
| `decl.interface` | interfaces, impls, constraints and static dispatch |
| `decl.try` | `Result` and `?` error propagation |
| `decl.closure` | function types and closures |
| `concurrency.blocks` | the blocks effect (not yet stable): which builtins and functions may wait |
| `concurrency.sendable` | the sendable classification (not yet stable): Static, Copy, Move, NotSendable |
| `concurrency.confined` | constants confined (not yet stable): which constants are not Static, and which functions may read them |
| `concurrency.actors` | actors (not yet stable): the declarations, links and messages `capstanc check` accepts and refuses |
| `stmt.control` | `if`, `while`, `for`, `break`, `continue` |
| `stmt.assign` | assignment and compound assignment, `++`, `--` |
| `stmt.match` | `match`, exhaustiveness, bindings |
| `expr.operators` | operators and precedence |
| `expr.order` | strict left-to-right evaluation |
| `expr.short_circuit` | `&&`/`||` suppress a trapping RHS when the result is already determined |
| `expr.interpolation` | `$"..."` interpolated strings |
| `expr.bitwise` | `& \| ^ ~ << >> >>>`, required parentheses, shift counts, hexadecimal literals, wrapping arithmetic |
| `builtins.io` | printing, files, arguments |
| `builtins.validators` | the ways out of `Tainted` |
| `builtins.escapers` | `escape_html`, `escape_log`, `escape_csv`, `escape_c`, `escape_json`, and the `CSource` constructors `c_ident`, `c_digits`, `c_string` |
| `builtins.sinks` | `sql_query` and `run` |
| `builtins.crypto` | hashing and password hashing |
| `builtins.host` | host-I/O handles and their issuers: display, shared memory, monotonic clock |
| `safety.banned` | dangerous C idioms and weak primitives that do not exist |
| `auth.policy` | policies and policy analysis |
| `auth.grant` | grants: creation, binding, restrictions |
| `auth.tests` | tests, `assert_denied`, `assert_granted`, mandatory denial tests |
| `memory.gc` | garbage collection |
| `memory.limits` | heap limit and stack-overflow guard |
| `runtime.checks` | safe stops with exit code 101 |
| `compiler.ranges` | checks left out only when proved unnecessary; `--keep-checks` |
| `diag.messages` | error message text, positions, suggestions |
| `diag.recovery` | every independent syntax error reported in one run, at most 50 |
| `warnings` | warnings and their CWE codes |
| `modes` | `--strict` and `--release` |
| `tools.fmt` | `capstan fmt`: layout rules, idempotence, comments, refusing unscannable input |
| `tools.lsp` | `capstan lsp`: the compiler's diagnostics over the Language Server Protocol, protocol errors, limits |
