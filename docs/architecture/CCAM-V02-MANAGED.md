# CCAM v0.2-M: the managed profile

**Status:** normative. RFC Amendment 1 was approved on 13 December 2026
(`DECISIONS-2026-12-13.md`, decision 1). Group 1 of the profile's amendment
(`docs/proposals/CCAM-V02-M-AMENDMENT-1.md`) was accepted the same day (decision 6), and the
profile is completed in place as `ccam-0.2-m`. The validator and reference evaluator are in
Capstan (`verification/ccam_m*.cap`; notes and open questions in `CCAM-V02-VALIDATOR.md`).
Points still open (the amendment's groups 2 and 3) are rejected by the validator as
`undecided:<question>`. No lowering, native lowering or proof is claimed yet. CCAM v0.1
(`CCAM.md`) is unchanged and remains a strict subset: every valid v0.1 program is a valid
v0.2-M program with the same meaning.

**Purpose:** define the abstract machine that the whole Capstan language lowers to, so
that CCAM can be the single semantic authority for the native compiler (RFC §3.3) and
the native backend can be validated against it (RFC §6). The profile must be able to
express the compiler itself, because the compiler is the first program it must run.

**Owner:** native-path lead (coordination issue #25; programme issues #458, #481).

## 1. Decisions

The open decisions recorded in `C-FREE-COMPILER-FEATURE-CLOSURE.md` §9 are settled as
follows. Each choice favours a smaller machine, fewer observable implementation details,
or a security property that the machine itself can check.

| Decision | Choice | Reason |
|---|---|---|
| Arena or collected heap | **One managed heap, collection unobservable.** The machine never frees; an implementation may reclaim any object that is unreachable. | The language is garbage-collected (SPEC, Memory and limits). An arena that never frees is a *conforming implementation* of this profile (section 7), so the compiler-arena work under #458 is kept as a special case, not lost. |
| Layouts | **Nominal**, from a closed descriptor table validated before execution | Matches source structs and enums; lets every access check the descriptor. |
| Strings | **Byte strings**, immutable, with a **security label** (section 4) | SPEC: strings are byte sequences. The label makes taint and secret rules checkable in CCAM, independently of the source checker. |
| Arrays | **Fixed-length cells**; growable lists are library records over arrays | Capacity never becomes observable; the machine stays small. |
| Maps | **Library code** over records and arrays | As the feature-closure document recommends. The per-process hash key is an explicit external input (section 9). |
| Optionals | **Explicit nullable reference types** `T?` with a checked unwrap | SPEC: there is no null outside `T?`. |
| Allocation cost and fuel | Each instruction one step; allocation additionally charges the heap envelope (section 7) | Keeps v0.1's step rule unchanged. |
| Trusted handle components | None in the semantics: references are opaque values; native representation is a backend obligation (section 11) | No pointer, address or integer is ever a reference. |
| Object format | Out of scope; per-target | RFC §10. |
| Generics | **Monomorphised before lowering**; CCAM never sees a type parameter | V0.5-DESIGN §1 (amendment 1, G1-14). |

Bounded scratch regions (`CCAM-MEMORY-EXTENSION.md`) remain a separate profile for
frame-scoped workspaces; nothing here depends on them.

## 2. Values and types

`Value ::= Int64(n) | Bool(b) | Ref(o) | None`

`Ref(o)` denotes an object identity `o`. Identities are abstract: they have no numeric
value, no ordering and no conversion to or from integers. `None` is the single value of
every optional type that holds no reference.

A register type is one of:

| Type tag | Holds |
|---|---|
| `int`, `bool` | as v0.1 |
| `ref D` | a reference to an object whose descriptor is exactly `D` |
| `ref D?` | `None` or a reference to an object with descriptor `D` |
| `bytes L` | a reference to an immutable byte string with security label `L` |
| `bytes L?` | `None` or such a string |
| `int?`, `bool?` | `None` or an integer / boolean (boxed: see section 5) |
| `int tainted`, `bool tainted`, `int tainted?`, `bool tainted?` | The same, computed from input (section 4) |
| `int binary`, `int binary?` | An integer read out of binary data, or computed from one (section 4) |
| `cap K` | an effect capability of kind `K` (section 8) |

There are no other types and no implicit conversions. `ref D` and `ref D?` are distinct;
`ref D` converts to `ref D?` only through an explicit `some` instruction, and back only
through `unwrap` (which traps on `None`) or a `branch_none` test.

## 3. Descriptors

A program carries a closed table of descriptors, validated in full before execution:

- **Record** `D`: an ordered list of fields, each with a register type and a mutability
  flag. Source structs, enum variants, grants, policy argument records and closure
  environments are records.
- **Array** `A`: one element register type. Every array object has a fixed length set at
  allocation.
- **Variant group** `G`: a closed set of record descriptors that share a tag; used for
  source enums, and for function values, which the compiler defunctionalises into enums
  before checking (SPEC, "Function types and closures"; there is no indirect call). `ref G`
  holds a reference to any member. A record belongs to at most one group. A member's
  reference becomes a `ref G` only through `as_group`, and a `ref G` becomes a member's
  reference only through `match_tag`, which must list every member; `get_field` does not apply
  to `ref G`. So no instruction can treat one variant as another.

Descriptor identities are module-qualified names, canonical after linking; two
descriptors with the same name are a validation error. A descriptor cannot refer to an
undeclared descriptor. Recursive record types are allowed (through references).

### 3a. Modules, attributes and access (amendment 1, G2-4)

Every descriptor and every function names the **module** that declares it (a name, as for
descriptors). A descriptor may carry attributes: `opaque` on a record (SPEC's opaque struct) or
on a variant group (an opaque enum), and `linear` on a record (SPEC's linear struct, checked as
below). An empty module is refused, so a
lowering cannot leave one unset. A record
field may be **private to** a module, which must be the record's own; every field of an opaque
record is private to its module. The validator **derives** who may do what from these
declarations alone; the program supplies no lists of permitted functions:

- a variant group lists only records declared in its own module (`variant_member_module`), so
  no module can reach another's opaque, private or linear record through a group it declares;
- `new_record` of an opaque or linear record, or of a record with a private field, only in a
  function of the declaring module (SPEC: no struct literal of these outside their file);
  `new_record` of a member of an opaque group, and `as_group` into an opaque group, only in the
  group's module (`construction_restricted`);
- `get_field` and `set_field` of a private field only in a function of that module, including on
  a member reference narrowed by `match_tag`, so matching on another module's variant never
  opens its private payload (`private_field`);
- a globals field may be private to the module that declares the constant (any module: the
  globals record holds the constants of every module), and `get_global` of it is valid only in a
  function of that module (`private_field`); init, generated to set every constant, writes all of
  them. The globals record takes no attribute;
- every descriptor and function also says whether its module **exports** it (review of #1131).
  A `call` to another module's function that is not exported is refused (`private_function`),
  and so is any type that names another module's descriptor that is not exported: a register
  type, a return type, a field or element type (`private_type`; a private constant's type is
  checked in the module that declares the constant). These are the source's CAP-PRIVATE. The
  lowering sets `exported` for a declaration the source lets other files use;
- a function of a Seachest module other than `seachest:api.cap` is called only from Seachest's
  own modules, exported or not (`seachest_internal`; the source's CWE-284), so a program reaches
  Seachest only through its public interface. The source's grant of Seachest's internals to
  the pinned compiler modules and Seachest's tests has no CCAM form, and CCAM grants none;
- every variant group of a Seachest module is opaque, marked or not, so only Seachest builds
  its results;
- Seachest's **test services** in `seachest:api.cap` (`seachest_open_known_answer_test`, whose
  caller's bytes seed the DRBG, and every `seachest_..._for_...test`, decided by name as the
  source checker decides them) are refused to every caller outside Seachest, whatever their flag
  (`seachest_test_service`; the source's CWE-489). The source admits Seachest's pinned tests in a
  `--seachest-tests` build; CCAM admits only a `test` function in a module the test
  toolchain's pins list as a Seachest test (G2-4c: `ccam_seachest_test_module`, from the
  `--seachest-tests` and `--seachest-test-services` lists), and none in production or before G2-4c;
- every **constant** (a field of the globals record) names the module that declares it and
  whether it exports it; a private constant (`private_to`) is private to that module and not
  exported, and no other record's field names a module (`invalid_field_module`,
  `invalid_privacy`). `get_global` of a constant another module does not export is
  `private_constant`, and of a constant of a Seachest file other than `api.cap` from outside
  Seachest `seachest_internal`; a constant's type is checked in its declaring module.

**The lowering's obligations.** The validator reads visibility only from these declarations, so
the lowering must set them as the source decides: `exported` outside Seachest exactly when the
declaration is `export`, and in Seachest unless it is `private` (Seachest's files see each
other's declarations), for functions, types and constants alike; a variant record takes its
enum's flag; the generated `P$bound` and `Grant<P>` take P's flag; and every constant names its
declaring module and takes its flag by the same rule. Seachest's test services are refused by
name whatever their flag, so a function's CCAM name is its source name, or that name qualified
with a prefix ending in `.` or `:`, the only separators (the validator tests the name whole and
after the last `.` or `:`).

**Modules are authenticated by content (G2-4c).** A module name is the source file's identity
(a path, or `seachest:<file>`). Reserved modules (`seachest:*`, `lib/*` and every module the
compiler pins as privileged) are valid only when the program's canonical fragment for them has
exactly the digest the build pinned (`CCAM-V02-VALIDATOR.md` §2b); a program's own modules are
not pinned, and a hand-written document is kept out of production by the toolchain, not the
validator.

**Linearity (G2-14, part a).** A register holds a linear value when its type is a reference
(optional or not) to a linear record, or to a variant group with a linear member. The validator
proves, over each function's control flow, that every linear value is released exactly once on
every path: by a call argument, a return, `move`, a store into a new linear record or a variant
(`new_record`, `as_group`, `some`, `unwrap`), `match_tag` (which moves the group's value into the
case's register), or `destroy` in the record's module. A function's linear parameters start
held. A linear optional that may be none (after `const_none`, or a linear optional parameter) is
a third state: `branch_none` and `unwrap` accept it, so SPEC's `Lease? x = none; if (let y = x)
{ ... }` is valid; it must still be tested before the function returns, it may not be
overwritten, and it does not join a held or released state unless the paths are made equal
explicitly (review of #1136, M1). Kept at a return or overwritten while held is `linear_leaked` or `linear_overwritten`
(CWE-772); consumed when already released is `linear_released_twice` (CWE-1341); read after
release is `linear_use_after_release` (CWE-672); paths that disagree at a join, including a
release inside a loop that may run again, are `linear_paths_differ`. A linear value may sit only
in a register or in a field of a linear record, never in a plain record, an array or a constant
(`linear_stored`); no other instruction takes one (`linear_misuse`).

**Linear fields and borrowing (G2-14, part b).** SPEC's open records: in the module that declares
a linear struct (for a variant's record, in any module that matched it), `get_field` of a
linear field moves it out, and the record is then open: it cannot be used or lent as a whole
(`linear_record_open`), the same field cannot move out again (`linear_released_twice`), and
`set_field` puts a moved field back (into a field that still holds one, `linear_overwritten`);
`destroy` ends a record only once all its linear fields are out (`linear_leaked`). A variant's
record of a linear enum is built, and ended once its payload is out, in any module (SPEC: an enum
value carrying a linear value is made anywhere, and a match binds its payload); this holds only
for a record the lowering marks `variant`, which must be in a group of its own module (review of
#1137): a linear struct listed in a group stays a linear struct, built, opened and ended only in
its module. A function lists
the parameters it **borrows** (`borrowed`; SPEC: a method borrows its receiver, an interface
method unless marked `take`): a borrowed linear parameter may be read and lent on, never
released, stored, overwritten or opened (`linear_borrowed_released`, CWE-1341), and it is not
released at the return; at a call, an argument in a borrowed position must be held and not
open, stays with the caller, and may not also be moved by the same call (`linear_borrow_conflict`).
SPEC's `h.f.method()` is lowered by moving `h.f` out, lending it, and putting it back, where the
function holds `h` and is of its module. Elsewhere, where `h` is itself borrowed or is a linear
struct of another module, `get_field` **lends** the field (step 2.15): the register holds it for the
next instruction alone, which must read a field of it or pass it in a borrowed position, and may not
also take `h` (`linear_borrow_conflict`). A `get_field` there that is followed by anything else is a
move, refused as before (`linear_borrowed_released`, `private_field`). `Secret`
and host authorities as Move values arrive with A10 (SPEC: "Move is not yet checked").

**A path that stops holds nothing to release** (review of #1136, L1). A linear value still held
on a path that ends in `trap`, a failed `check`, `unwrap` of `None` or any other trap is accepted:
the program stops there, and SPEC's "every path" covers the ways out of a function that continue
the program (returns, `break`, `continue`). Whether stopping while holding a kernel resource is
acceptable is the kernel profile's question (K1.1), not this profile's.

**Sink types (G2-6).** A record may be a sink type: `CSource`, `CChunk`, `Url`, `RelPath`,
`PathName`, `NetAddress` or `Arg` (SPEC's types that are safe by construction and are not text
labels; `Html`, `LogText` and `CsvText` are the labels of §4). A sink record is opaque, is
deeply immutable (its fields are `int`, `bool` or byte strings, or references to records of the
same module that are themselves deeply immutable; no array or group), is the only descriptor of its kind, and is declared only by a reserved module,
so only that module's pinned code builds or reads one (`invalid_sink`, `duplicate_sink`). The
module of `RelPath` and `PathName` is `core:path`, and that of `Url` is `core:url`, which the lowering writes. The
effects that take a sink type (G2-2) accept exactly that descriptor.

**Roles and grants (G2-4b, G2-5).** A function may carry a role: `policy`, `protected` or
`authorize` (each of the last two naming its policy P), or `test`. A record may be the grant of a
policy P (SPEC's `Grant<P>`), and a record may be `sensitive`. The validator checks SPEC's
§Authorisation rules on them:

- a policy returns `bool`; `protected(P)` takes `Grant<P>` as its first parameter; `authorize P`
  returns `Grant<P>?` (`policy_signature`, `protected_signature`, `authorize_signature`,
  `invalid_role`, `invalid_grant`);
- a grant's fields are immutable, so the values P approved cannot be changed once bound, and its
  policy must be visible in the grant's module (`invalid_grant`, `private_function`);
- a grant is made only by `new_record` in authorize for its policy (`grant_forged`); its bound
  values are read only in authorize and protected code for that policy (`grant_read`); it is never
  a field, array element or variant member (`grant_stored`), returned by anything but authorize
  (`grant_returned`), or taken by anything but a protected function's first parameter
  (`grant_parameter`);
- a sensitive record's fields are read or written only in protected functions, policies and tests
  (`sensitive_access`, CWE-862); values are made and passed anywhere;
- a policy decides and does not act: nothing it runs, itself or through any call, writes a field,
  cell or constant, performs an effect, or calls a protected function (`policy_acts`). It may ask
  another policy by calling authorize, which runs nothing but policies;
- `ref_same` (identity of two non-optional references of one descriptor, giving `bool`) only in
  policies and authorize (`ref_same_restricted`);
- authorize for P is generated, so its shape is fixed (review of #1132, B1): exactly one per P
  (`authorize_duplicate`), in P's module (`authorize_module`), consisting of a call of P on its
  own parameters, a branch on the result, the grant built from those parameters on the true
  branch and returned as `some`, and `none` returned otherwise (`authorize_shape`); the grant's
  fields have P's parameter types, and the result, grant and optional registers are none of the
  parameters and distinct (review H1: otherwise P's result could overwrite the value it
  approved before the grant binds it; the prologue and `P$bound` have the same rule);
- only authorize for P calls P (decision 4 of 14 December, as David corrected it the same day;
  `policy_called`, CWE-862 as in the source checker), besides the protected prologue's call
  that is part of its generated shape, so neither main, tests, protected functions, other
  policies nor a defunctionalised dispatch function can ask a policy about a sensitive record;
- role `test` is refused (`test_role_restricted`) until the validator can tell a test-toolchain
  document from a production one (G2-4c), since a test function reads sensitive records; and only
  test code may call a test function (`test_called`).

- **every call of a protected function checks its grant** (review of #1132, B2; the
  coordinator's option a): protected(P) begins with a fixed prologue that reads each field of
  the grant, calls the generated binding policy `P$bound` on the fields and the arguments bound
  to them (the mapping is canonical, as the lowering takes it from the source: for each type, the
  function's i-th parameter of that type binds P's i-th role of that type; it takes every role of
  a repeated type or none, SPEC's CWE-639 rule; a role it does not take compares the field with
  itself; otherwise `protected_roles`), `check`s the result with a CWE-639 diagnostic, calls P on
  the grant's fields again and `check`s that with a CWE-367 diagnostic; nothing precedes it,
  and nothing after it calls P or `P$bound` (`protected_prologue`, `policy_called`).
  `P$bound` (role `bound`, naming P) is the only one for P, in P's module (`binding_duplicate`,
  `binding_module`), called only by protected prologues (`binding_called`), and has a fixed
  shape: the roles in order, each compared and a branch to one `return false` where it differs
  (`binding_shape`): `ref_same` for a reference to a record, `eq_i` for `int`, `bytes_eq` for a byte
  string, a branch on each for `bool`, `branch_none` on each and then the value for an optional, and
  `match_tag` on each and then every field of the variant for an enum (step 2.12), to a depth of
  eight. A function may make the comparison in several calls, each followed by its check, where a
  call compares some of its parameters and the other fields with themselves; every parameter is
  compared by one of the calls, but for a capability that is not a directory, which the source's
  function does not declare. `ref_same` stays within policies, authorize and binding policies.

 A policy's termination is also a side channel: a policy that traps or fails a check on
some inputs and not others tells its caller one bit about a sensitive record through the outcome;
the validator does not close it (it would need total policies), and the source's policy analysis
is the defence (review L1).

`lockable` (G3-4) is reserved and refused until its rules are in the validator. A lowering bug can still declare a descriptor or a function in the wrong module; the
restriction is then wrong in the same way as the declaration, which is what the source checker
also reads, and no list of exceptions exists to get wrong separately.

## 4. Security labels on byte strings

Every byte string carries exactly one label from a closed set that mirrors the source
types:

`L ::= trusted | tainted | secret | html | log | csv | sql | shell`

The label is part of the static register type and of the object. The validator enforces
the following, whatever the program says:

1. **Only declared sanitisers change a label.** The instruction `relabel` exists for
   exactly the conversions in the table below, each naming a library sanitiser whose
   result the validator accepts. Every other label change is a validation error.
2. **Sinks accept only their labels.** `print` and `println` (terminal output) accept `log`
   and `write` (a data channel) only `trusted` (G1-11); file writers accept the labels SPEC
   allows for each; `secret` is accepted by no output sink.
3. **Secrets do not flow into non-secret values.** No instruction reads the bytes of a
   `secret` string except `secret_eq` (constant-time comparison) and the declared key
   derivation and hashing intrinsics; their results are `bool` or labelled `secret`/
   `trusted` as SPEC states (a password hash record is `trusted`).
4. **Concatenation** is defined only where SPEC allows it (for example `html` with `html`
   or `trusted`), and the result label is the table's.

| From | To | Only via |
|---|---|---|
| `tainted` | `trusted` | `validate_*` intrinsics (result `bytes trusted?`) |
| `tainted`, `trusted` | `html` / `log` / `csv` / `json` | `escape_html` / `escape_log` / `escape_csv` / `escape_json` |
| `tainted`, `trusted` | `trusted` (JSON or C text) | `escape_json` / `escape_c` |
| any | `tainted` | `taint` (always allowed: it only loses trust) |
| any but `secret` | `binary` | `bytes_of_text` |
| `binary` | `tainted` | `text_of_bytes` (result `bytes tainted?`) |
| `secret` | `tainted` | `secret_text`, in `seachest:builtins.cap` alone: a `Secret` given to a hash or password builtin |
| `trusted` | `secret` | `secret_env` and the hashing intrinsics |

**Integers and booleans.** Scalars drawn from input stay labelled (`int tainted`, `bool tainted`; the
source's `Tainted int` and `Tainted bool`; decision 9, I3). A labelled operand labels every result
computed from it, a labelled number turned into text gives `tainted` text (decision 11), and decoded
numbers keep their label everywhere (decision 19). The entry's result, `exit`'s status, an array's
length and every bound of an input effect are plain `int`. One result is not labelled: `bytes_eq` of a
whole `tainted` value with fixed text that the same block spells out, which is a decision the program
names (`IMPLICIT-FLOW-V0.1.md`, R6; `CCAM-V02-VALIDATOR.md` §3c). A position computed from input selects only
labelled values, and a plain number or truth value that it selects from an array is read with a label.

**Binary data** (amendment 1, G2-16). `bytes binary` is data that is not text (the source's `Bytes`): it
joins only binary data, no sink takes it, and it becomes text only through `text_of_bytes`, which
gives `tainted` text of well-formed UTF-8 with no NUL, or `None`. An integer read out of it or
computed from one is an `int binary` (`ByteInt`), and never an `int` or an `int tainted`; a comparison
of one is a `bool tainted`. One such integer as a byte of text is `tainted`, and its digits are
`tainted` or `log`. Wherever a rule speaks of input, binary data and its integers are input.

**Choices.** A branch may test a labelled value. Where control repeats, what such a branch decides may
not write, print, store, return or join fixed `log` or `csv` text that its encoder would have changed,
and `trusted` text rebuilt under such branches reaches neither `write` nor `html` (M-LABEL-02;
decision 9, I8, mirrors the source rules R3 to R6; `CCAM-V02-VALIDATOR.md` §3c has the exact rule).

There is no escape hatch: `trust()` is deleted from the language (S0 of the sink types), and
no audited relabel exists (amendment 1, G1-12).

**Literals** may carry `trusted`, `tainted`, `html`, `log`, `csv` or `json`, never `secret` (a secret in
the program text would be a hard-coded credential, CWE-798). **Concatenation** follows SPEC's
rule for `+`: `trusted+trusted` gives `trusted`; `tainted` with `trusted` or `tainted` gives
`tainted`; `html` with `html` or `trusted` gives `html`; `log+log` gives `log`; `csv+csv` gives
`csv`, and `json+json` gives `json`. `LogText`, `CsvText` and `JsonText` join only fixed text, so the lowering
emits fixed text as a literal with that label and passes computed text through the escaper; `log`, `csv` or
`json` joined to a `trusted` value is invalid (G1-9, G1-10). `json` is a part of a JSON document, for the
operations that write one (section 8); `escape_json` gives it, or `trusted` text as before.

This is the profile's main security addition over v0.1. The source checker already
enforces these rules; the CCAM validator enforces them again, on the program actually
lowered, with code that shares nothing with the checker. A lowering bug or a checker bug
that lets tainted data reach a sink is a CCAM validation error.

## 5. Heap and objects

The heap is a finite partial map from identities to objects:

- `Record(D, fields)`, each field a value of its declared type or *uninitialised*;
- `Array(A, cells)`, fixed length, each cell a value of the element type or
  *uninitialised*;
- `Bytes(L, b0 … bn-1)`, immutable, `0 <= bi <= 255`;
- `Box(int | bool, v)`, immutable, for `int?` and `bool?` payloads.

`new_record` initialises every field (SPEC: a struct literal names every field, CWE-908), so
`uninitialised_field` arises only for globals (§5a) and as a defensive trap.

Allocation always yields an identity distinct from every identity allocated before in
the same execution. Reading an uninitialised field or cell traps
(`uninitialised_field`). Objects are never freed by the program.

**Collection is unobservable.** No instruction can observe whether, when or how
unreachable objects are reclaimed, or the order of identities. An implementation may
reclaim any object not reachable from the roots (all registers of all frames, all
globals, and the capability table) through reference fields, cells and boxes.

## 5a. Globals

Source constants become **globals** (amendment 1, G1-6). A program may name a globals record
descriptor, all of whose fields are immutable, and an **init** function, which takes no
arguments, returns nothing, is not the entry and is called by no instruction. Before anything
runs, the machine allocates the globals record with every field uninitialised and runs init;
when init returns, the entry starts. `init_global` writes a field once and is valid only in
init. `get_global` reads a field. The validator proves definite assignment over init's control
flow (SPEC makes reading a constant before it has a value a compile error, CWE-457): no field is
written twice on any path, loops included; nothing init reads, itself or through the functions
it calls, is read before it is written on every path; and every field is written on every path
to init's return. So a second write (`already_initialised`) and a read of an unset field
(`uninitialised_field`) are validation errors, and the evaluator's traps for them are only
defensive. The globals record is made by the machine alone: no `new_record` builds one, and it
is no variant member. The globals record is a root. No instruction can change a constant after
init.

**Immutable binding, not deep immutability.** As in SPEC, what cannot change is the binding: a
globals field always refers to the same value. The object it refers to may be changed by
sequential code where its own type allows (an array cell, a mutable record field): SPEC lets a
program change a constant's object (`C.push(...)` on a `const List`; "sequential programs keep
such constants"), and the validator accepts what the checker accepts (I8). The validator
computes, for each globals field, whether it is **Static** in SPEC's sense ("Concurrency:
constants confined"), failing closed where CCAM cannot yet tell: its type is `int` or `bool`
or an optional of these, or it is a byte string initialised by a literal (every path writes it
from a `bytes_lit`). Every other field (records, arrays, every variant group, computed strings)
is **confined**, however immutable it is. SPEC's payload-free enums are Static, but in CCAM a
defunctionalised function value with no captures (G1-13) is the same shape, a group of
field-less records, and function values are confined (decision 17); so every group is confined
until the profile can mark a plain source enum positively. The
actor profile (amendment 1, G3-1) enforces A5 (an actor other than `Main` reads only Static
globals) and decision 17 (no actor reads a global that can hold a function value) on this
classification.

## 6. Instructions

All v0.1 instructions are unchanged. The profile adds the following, each one step.
Operands are read left to right; every listed check happens before any state changes;
the first failing check determines the trap.

| Instruction | Fields | Semantics and checks |
|---|---|---|
| `and_i`, `or_i`, `xor_i`, `not_i` | `dst, lhs, rhs`; `not_i`: `dst, src` | the bits of the two's complement integers (amendment 1, G2-1, as SPEC defines each operator). Labels and origin marks as for `add_i`. |
| `shl_i`, `shr_i`, `ushr_i` | `dst, lhs, rhs` | `0 <= rhs <= 63`, else `invalid_shift`; `shl_i` stops with `integer_overflow` if `shr_i` of its result by `rhs` is not `lhs`; `shr_i` copies the sign bit in, `ushr_i` zeros. The count is an operand for labels (G2-1). |
| `wrapping_add`, `wrapping_sub`, `wrapping_mul`, `wrapping_shl` | `dst, lhs, rhs` | the result modulo 2^64; `wrapping_shl` stops with `invalid_shift` as above (G2-1). |
| `new_record` | `dst, desc, args` | Allocate a record of `desc` with fields initialised from `args` in order (types exact); `heap_exhausted` per section 7. |
| `get_field` | `dst, obj, field` | `obj` a non-optional `ref D` (the lowering unwraps optionals first, as SPEC's `if (let …)` requires); field initialised; result type exact. |
| `set_field` | `obj, field, src` | field mutable; `src` type exact. |
| `new_array` | `dst, desc, len, init` | `0 <= len <= 2^31`; else `invalid_length`. Every cell set to `init`. |
| `array_len` | `dst, arr` | |
| `array_get` | `dst, arr, index` | `0 <= index < len`; else `index_out_of_bounds`. |
| `array_set` | `arr, index, src` | as `array_get`. |
| `array_copy` | `dst_arr, dst_at, src_arr, src_at, count` | both ranges within bounds, checked without overflow; overlapping copies behave as if through a temporary. |
| `bytes_lit` | `dst, literal` | `literal` indexes the program's literal table; label from the register type. Literals are interned: equal literals may share an identity, which is unobservable because byte strings are immutable and identities cannot be compared. |
| `bytes_len`, `bytes_at` | `dst, s[, index]` | `bytes_at` bounds-checked, result `0..255`. |
| `bytes_slice` | `dst, s, from, to` | `0 <= from <= to <= len`; label preserved. |
| `bytes_concat` | `dst, a, b` | result label per section 4; total length `<= 2^31`. |
| `bytes_from_byte` | `dst, b` | `0 <= b <= 255`; else `invalid_byte`. Label from the register type: `trusted` or `tainted`, and only `tainted` if `b` is labelled. |
| `bytes_eq` | `dst, a, b` | byte equality; rejected statically for `secret`. |
| `bytes_cmp` | `dst, a, b` | lexicographic order as `-1, 0, 1`; rejected for `secret`. |
| `int_to_bytes` | `dst, n` | decimal; `trusted` or `tainted`, and only `tainted` if `n` is labelled. |
| `relabel` | `dst, src, via` | only the conversions of section 4; `via` names the sanitiser. |
| `some`, `unwrap` | `dst, src` | `unwrap` traps `none_unwrapped` on `None`. |
| `const_none` | `dst` | `dst` must be an optional type. |
| `branch_none` | `src, if_none, if_some` | |
| `box`, `unbox` | `dst, src` | for `int?` and `bool?`; `unbox` traps `none_unwrapped` on `None`. |
| `as_group` | `dst, src` | `src` is `ref D`, `dst` is `ref G`, and D is a member of G. Cannot fail. |
| `match_tag` | `obj, cases` | `obj` is a non-optional `ref G`; `cases` lists every member of G exactly once as `{desc, dst, target}`. Writes the narrowed `ref D` to the case's `dst` and jumps to its `target`. No default. A terminator. Each case's target is distinct and is entered only from this `match_tag` (no other jump, branch or fall-through reaches it, and it is not the function's first instruction). |
| `destroy` | `src` | ends the linear record in `src` (no run-time effect); only in the record's module, and only of a record with no linear field (G2-14a). |
| `get_global` | `dst, field` | §5a; a read before the write is a validation error (defensive trap `uninitialised_field`). |
| `init_global` | `field, src` | §5a; only in init; a second write is a validation error (defensive trap `already_initialised`). |
| `ref_same` | `dst, a, b` | identity equality of two non-optional references of one descriptor, giving `bool`; only in policies and authorize (G2-5; SPEC: struct identity is not a general `==`). |
| `check` | `cond, diag` | if `cond` is false, trap `check_failed` with detail `diag` (section 10). |
| `secret_eq` | `dst, a, b` | `a` is a `secret`, and `b` a `secret`, `trusted` or `tainted` (G2-8); the result is a `bool`, the program's own. Constant-time comparison obligation (section 11). A secret's `bytes_len` is public (G2-7). |
| `intrinsic` | `dst, name, args` | a closed table of library primitives that are not expressible more cheaply in the machine (hashing, key derivation, `validate_*`, `escape_*`); each has a reference definition in Capstan and a declared label signature. Admitted: `escape_log`, `escape_html`, `escape_csv`, `escape_json`, `escape_c`, `validate_ident`, `validate_int`, `validate_path`, `validate_name` (one operand), `bytes_of_text` and `text_of_bytes` (one operand, G2-16), and `validate_range` (the text and two integers). An escaper takes any text but `secret`; a validator takes `tainted` text, and one of paths `trusted` text too, and gives an optional (amendment 1, R1). Three more, `c_ident`, `c_string` and `c_concat`, only in the module of C source (G2-6), and `unmark`, only in the program that the validator pins whole (G2-15). |
| `effect` | `dst, cap, op, args` | section 8. |

Globals are the record of §5a; there are no other globals.

## 7. Resources

All v0.1 limits apply (`max_steps`, `max_depth`). The heap adds an **envelope**:

- The machine configuration declares `heap_guarantee` `G` in bytes.
- The *reachable size* of a state is the sum, over objects reachable from the roots, of
  a fixed abstract size: records and arrays `16 + 8 × (fields or cells)`, byte strings
  `16 + length` rounded up to 8, boxes 24.
- An allocation **must succeed** if the reachable size after it is at most `G`.
- An allocation **may** trap `heap_exhausted` otherwise. Only allocating instructions
  may raise it.

This states, without describing any collector, the property the native heap limit
provides: a program whose live data fits never fails, and running out of memory is a
defined trap at an allocation, never undefined behaviour. An arena that never frees
satisfies it when `G` is at least everything the program allocates; a collector
satisfies it with an implementation-specific relation between `G` and the configured
heap limit, which the backend must state and justify (section 11).

`call_depth_exceeded` is likewise a *may* outcome at a call when the implementation's
stack is exhausted, provided the depth is above a declared `depth_guarantee`.

## 8. Effects and capabilities

A program can affect or observe the world only through `effect` instructions, and each
needs a capability value of the right kind. The entry function receives one capability
of each kind the program's manifest declares; capabilities cannot be created any other
way, cannot be stored in the heap except in records whose descriptor declares a
capability field (or, a `directory`, an `environment` or an `output`, in an array of them), and cannot be converted to anything.

| Kind | Operations |
|---|---|
| `stdout`, `stderr` | `print(bytes log)`, `println(bytes log)`, `write(bytes trusted)`, `flush` |
| `stdin` | `read_line(max)`, `read_bytes(n)` (results `bytes tainted?`) |
| `args` | `arg_count` (result `int tainted`), `arg(i, max)` (result `bytes tainted?`) |
| `env` | `env(name, max)` (result `tainted?`; not admitted), `secret_env(name)` (result `secret?`); the lowering uses the operations of `host` instead |
| `exit` | `exit(code)`, `code` in 0..255 (otherwise trap `exit_status`, G2-17; decision 20 of 20 December 2026) |
| `random` | `random_bytes(n)`, `n` in 1..256 (result `bytes tainted`); Seachest's modules only |
| `module` | `module_flags(n)`, `module_steps(n)`, `module_clock`, `module_darwin` (results `int`); `module_code`, `module_digest` (results `bytes tainted`); `module_stop(place, why, cwe)`; Seachest's modules only |
| `environment` | `env_get:NAME(max)` (result `bytes tainted?`), `host_close` |
| `output` | `stdout_write(bytes trusted)`; `stdout_write_html`, `stdout_write_csv`, `stdout_write_log`, `stdout_write_json` (`bytes` of that label) (results `int`); `host_close` |
| `host` | `host_env:NAMES` (result `cap environment?`), `host_stdout` (result `cap output?`), `secret_env:NAME(max)` (result `bytes secret?`), `host_start_directory:R`, `host_temp_directory`, `host_arg_directory:R(i)`, `host_arg_parent:R(i)` (results `cap directory?`) |
| `directory` | `dir_sub:R(path)` (result `cap directory?`); `dir_read(path, max)` (result `bytes tainted?`); `dir_list(max)`, `dir_list(path, max)` (result an optional reference to an array of `bytes tainted?`); `dir_error`; `dir_write`, `dir_create` (`path`, `bytes trusted`); `dir_write_html`, `dir_write_csv`, `dir_write_log`, `dir_write_json` (`path`, `bytes` of that label); `dir_write_c`, `arg_write_c` (`path`, a `CSource`), only in the program that the validator pins whole; `dir_make(path)`, `dir_remove(path)`, `dir_remove_dir(path)` (results `int`); `host_close` |

The kinds are the language's authorities (G1-11 and G2-2a, decision 2 of 14 December):
`StandardOutput` and `StandardError` for `stdout` and `stderr`, `StandardInput`, `Args`,
`Environment`, `Exit` and `Random`. `print` models the language's `print`, whose computed
parts the compiler has encoded (`log`), and `println` its `println`: the same bytes and then one line
feed, in one event. `write` is an older form of a data channel, and takes trusted text only; the language's
`stdout_write` is the operations of `output` (below). An argument longer than `max`, a line longer than its bound, a
bound of `arg` or `read_line` outside 0..2^20, or a count of `read_bytes` outside 0..2^30 is
`effect_failed` (CWE-789), as in SPEC and the runtime; an index out of range and end of input
give `None`, except that `read_bytes(0)` is always the empty string, even at end of input.

**Seachest's own operations (G2-2c).** `random` and `module` are for Capstan's cryptographic library alone: in any module
but `seachest:...` their operations are refused (`seachest_internal`). `module` is what the library keeps for a whole run
and learns from the system: its flags, which are only ever set; the calibration of its noise source, set once; the clock
that source reads; whether the system is Darwin; the library's own sealed code and digest, empty where nothing is
sealed; and the stop after a failed self-test (`module_stopped`).

**The environment (G2-2c).** `host_env:LANG,HOME` gives an `environment`, which grants those variables and no
others. The names are part of the operation's name, as a directory's rights are, so a reader of the document sees
every variable a program can read, and no value chooses one. They are 1 to 32, each once, each a letter or `_`
and then letters, digits and `_`, at most 128 bytes (`effect_names`). `env_get:LANG(max)` gives input's text, or
`None` if the variable is not set. `secret_env:KEY(max)`, an operation of `host`, gives a secret.

- A program that reads a variable grants it somewhere (`env_not_granted`), and none that it reads as a secret is
  also granted (`env_secret_granted`, CWE-200). The older kind `env` names its variable in a register, so a
  program with that kind grants nothing.
- Whether the environment at hand grants the variable is asked when the program runs: a closed one stops it with
  `effect_failed` (CWE-672), and one that does not grant it with CWE-862, in that order and before the bound. A
  bound outside 0..2^20 or a longer value is `effect_failed` (CWE-789).
- An `environment`, like a `directory`, may be none, may be held in a record or an array, and is a value that a
  policy's roles must cover.
- The record of a run gives the variables. It has no set-user-ID process, in which the runtimes give `None`.

**Standard output as a data channel.** `host_stdout` gives an `output`, the source's `StandardOutput` (sink types,
S1). Text goes out as it is, for another program to read, so each format has an operation that takes its label and no
other, as a file's has. What `print` and `println` wrote before comes out before it. The result is 0, or -2
(`CAP_HE_INVALID_CAPABILITY`) for an `output` that is closed, and then nothing is written. The model's standard output
does not fail, as a real one can.

**Directories (G2-2b).** The language opens a file only beneath a directory it was given, by a path that has
no way out of it. So does the profile, and nothing in it turns text into a place.

- `host` is the right to begin with a directory. Only the entry is given it, as the source allows only
  `main` to begin with one. `directory` is one directory. No manifest can ask for one: a value of that kind
  comes only from the operations above. It, `environment` and `output` are the kinds that have an optional type, since asking
  for one can fail.
- `R` is the rights, one or more of `read`, `write`, `create` and `list` in that order, joined by dots
  (`dir_sub:read.list`). They are part of the operation's name because the language requires fixed text: a
  reader of the document, or a tool, sees every right a program can have. `dir_sub` cannot give a right that its
  directory lacks. An operation with rights it does not take, without those it needs, or with
  another spelling is `effect_rights`.
- `path` is a reference to the sink type `RelPath` (section 3a) and to nothing else, so only the pinned module
  of paths can have made it.
- Closing a directory closes those that were made from it. An operation on a closed directory gives the
  runtime's error for that, and never reaches another directory.
- Written text carries the operation's label. For `dir_write` and `dir_create` it is plain text that input
  had no part in choosing, as for `write`. The three format writers refuse a name that has not
  their format's extension, and that alone (CWE-434).
- The error numbers are the runtime's (`dir_error`). A `max` of `dir_read` outside 0..2^30 or of `dir_list`
  outside 1..2^20 is `effect_failed` (CWE-789).
- A change is an event of the trace: what was done, where (`start/a.txt`), and the bytes written.

The validator checks label signatures on every effect (section 4). The observable
behaviour of a program is its trace of effects plus its outcome (section 10); two
implementations conform only if they produce the same trace for the same inputs.

## 9. Determinism and external inputs

For a fixed validated program, configuration and **input record** — the argument
vector, environment, standard input, file contents, the bytes returned by `random` and the clock of `module` —
execution has exactly one transition sequence, one trace and one outcome, except for the
`may` resource traps of section 7. The files are those of the directories the run begins with, as they were at
its start: what the program changes, it changes in the machine's own copy. A record may leave out
what it does not hold; a program that asks for it then traps `input_incomplete`, which is a fact about the
record and no outcome of the program's. The per-process hash key of `Map` is drawn from
`random` by the library at its first use, so differential tests can fix it.

## 10. Observable outcomes and traps

Outcomes extend v0.1: `Halt(v)`, `HaltVoid`, `Exit(code)`, or `Trap(code, function, pc,
detail)`.

New trap codes: `index_out_of_bounds`, `invalid_length`, `invalid_byte`,
`none_unwrapped`, `uninitialised_field`, `already_initialised`, `heap_exhausted`, `check_failed`,
`effect_failed`, `exit_status`, `input_incomplete` (section 9), and the defensive `invalid_reference`, `descriptor_mismatch` (which
validation makes unreachable).

**Exit status (G2-17, decision 2 of 14 December, matching the language's decision 3).** A
process status is in 0..255; the kernel keeps only the low 8 bits, so `exit(256)` would
report success. `exit(code)` with `code` outside 0..255 traps `exit_status` (detail
`CWE-681`), reported as `runtime check failed: exit status outside 0..255 [CWE-681
prevented]` with status 101. `Halt(v)` keeps the entry's whole result (differential tests
compare it), and when the entry returns `int` the process status is `v` if it is in 0..255;
otherwise `runtime check failed: main returned an exit status outside 0..255 [CWE-681
prevented]` with status 101. `HaltVoid` is status 0 and `Exit(c)` is status `c`. The
evaluator gives this mapping as `ccam_m_status`; the freestanding x86-64 backend
(`verification/ccam_native_x64.cap`) checks main's result the same way. The direct ELF
image writes main's whole result to its result descriptor and is not a process status.
The fixed trap code `exit_status` (rather than `check_failed` with a diagnostic the program
supplies), so that a program never chooses its own failure message, is approved: decision 20 of
20 December 2026 (#1176).

Source programs report a failed run-time check as `runtime check failed: <message>
[CWE-n prevented]` with status 101. The program carries a closed **diagnostic table**:
each entry is a message, a CWE identifier and a source location. `check_failed` carries
an index into it, and every machine trap code maps to a fixed message and CWE (for
example `integer_overflow` to the source runtime's overflow message and CWE-190/191,
`invalid_shift` to CWE-1335,
`index_out_of_bounds` to CWE-125/787 by access direction, `heap_exhausted` to CWE-400,
`call_depth_exceeded` to CWE-674). The source-level output is therefore a function of
the CCAM outcome, and the native backend reproduces it exactly.

## 11. Obligations on native implementations

A native backend for this profile must state and discharge:

1. **Representation.** A reference is represented so that it cannot be forged from an
   integer and never denotes a reclaimed object (SPEC: reuse of storage creates a new
   identity).
2. **Root completeness.** Every reference reachable in the abstract state at a point
   where collection can happen is found by the collector. (Evidence today: the
   collector's stack maps, `CAPSTAN_GC_VERIFY`, and the fault-injection tests.)
3. **The heap envelope** of section 7: the relation between `heap_guarantee` and the
   configured heap limit.
4. **Wiping.** Storage of reclaimed `secret` strings is zeroed before reuse (SPEC,
   CWE-244); the current native collector wipes every freed block.
5. **Constant time.** `secret_eq` and the secret-reading intrinsics run in time
   independent of secret bytes at the machine-code level.
6. **Traps and outputs** reproduce section 10 exactly, including the source-level
   message, CWE and status.
7. **Effects** happen in trace order and only through the declared OS adapter.

## 12. Proof obligations

| ID | Proposition |
|---|---|
| M-TYPE-01 | Validation implies every register, field and cell always holds a value of its declared type (preservation). |
| M-PROG-01 | A validated state either halts, exits, traps with a listed code, or steps (progress). |
| M-LABEL-01 | No trace contains bytes derived from a `tainted` string at a sink that does not accept `tainted`, except through a listed sanitiser or an audited `trust` site (label soundness). |
| M-LABEL-02 | Where control repeats, no trace contains fixed text that a `tainted` value chose at a sink whose encoder would have changed it (section 4, "Choices"). |
| M-SECRET-01 | No trace contains bytes derived from a `secret` string, except through the listed intrinsics (secret confinement). |
| M-GC-01 | Reclaiming any set of unreachable objects does not change the trace or outcome (collection is unobservable). |
| M-ENV-01 | A run whose reachable size stays within `G` never traps `heap_exhausted`. |
| M-DET-01 | Section 9 determinism. |
| M-SUB-01 | Every v0.1 program has the same outcome under v0.2-M. |

These are stated against the evaluator's transition relation; the Lean model of v0.1
(`formal/`) is the starting point, and `formal/CCAMHeap.lean`'s allocation lemmas carry
over to `new_record` and `new_array`.

## 13. Conformance

The conformance vectors are Capstan programs under `verification/`, run by the
reference evaluator, the native backend and (later) the Lean model. The first acceptance
test of the profile is the compiler itself: every module of `compiler/` lowers to valid
v0.2-M, and the compiler run in the evaluator produces the same output as the C and
native builds on the conformance programs.

## 14. Versioning

The profile name is `ccam-0.2-m`. A program declares it in its envelope; a v0.1
implementation rejects it. Amendment 1 completes this profile in place (decision 6 of 13
December 2026), because no proof had yet been stated against it; once its open points are
decided and proofs are stated, it is frozen, and later changes need a new version. Existing v0.1 instructions keep their meaning. New
instructions, labels, effects or descriptor kinds need a new profile version.
