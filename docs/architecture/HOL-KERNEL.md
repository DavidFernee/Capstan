# The Capstan HOL proof kernel

**Status:** implemented (`lib/hol/kernel.cap`, about 1,300 lines with comments and proof
logging), tested (`lib/hol/kernel_tests.cap`, and `tests/run.sh` section "HOL proof
kernel"). It is the proof of record for proving the compiler in Capstan itself (option A;
[RFC Amendment 2](NATIVE-COMPILER-ARCHITECTURE-RFC.md#22-amendment-2-the-proof-route-one-semantics-three-verification-roles)):
the trusted core that every later proof is checked by. Theorems about model compilers are
proved on it, up to theorem 6 of [E2E-SLICE.md](E2E-SLICE.md); no theorem yet covers the
production compiler's own code.

## What it is

A proof checker for higher-order logic in the LCF style, written in Capstan. The logic is
HOL Light's: the simply typed lambda calculus with type variables, equality and Hilbert
choice as the primitive constants, and the standard three axioms. It is the logic of
HOL4, in which CakeML is verified, and of HOL Light, whose kernel has been verified in
HOL4 itself (the Candle project). Capstan theorems can therefore be checked against, or
exported to, those systems.

| Primitive | Function |
|---|---|
| REFL, TRANS, MK_COMB, ABS, BETA, ASSUME, EQ_MP, DEDUCT_ANTISYM_RULE, INST_TYPE, INST | `hol_refl` … `hol_inst` |
| Definitions of constants | `hol_new_definition` |
| Definitions of types | `hol_new_type_definition` |
| Axioms | `hol_eta`, `hol_axiom_select`, `hol_axiom_infinity` |
| Logical constants (definitions, as in HOL Light) | `hol_def_truth`, `_forall`, `_and`, `_imp`, `_exists`, `_false`, `_not`, `_one_one`, `_onto` |

`BETA` is the general rule `(\x. t) a = t[a/x]`; HOL Light's kernel restricts it to
`a = x` and derives the general form, which is equivalent.

## Why a theorem can be trusted

1. **Theorems cannot be forged.** `Thm`, `HolTerm` and `HolType` are `opaque` structs:
   only code in `kernel.cap` can construct them or read or change their fields. The
   compiler enforces this (CAP-PRIVATE), and the tests check that constructing a theorem,
   emptying its hypotheses or altering a term inside it are all refused at compile time.
   Accessors return copies, never the lists a theorem is built from.
   The same holds for the kernel's own helpers. Functions such as `k_mk_thm` build a theorem
   or a term with none of a rule's checks, so each of them is `private` to `kernel.cap`: only
   the `hol_` rules and accessors and the read-only `raw_` view leave the file. Until
   8 December 2026 they were not private, and a file that imported the kernel could call
   `k_mk_thm` and obtain `|- F`; no library did (no file outside the kernel names one), but
   the claim above was not true of the code. The tests now try the unchecked constructors from
   outside, and check that every top-level function not named `hol_` or `raw_` is closed to
   other files.
2. **No variable capture.** Bound variables are de Bruijn indices, and every term handed
   out is locally closed, so substitution and type instantiation cannot capture a
   variable. Name-based kernels need capture-avoiding renaming here, historically the
   most error-prone part of a HOL kernel.
3. **No global state.** A defined constant's identity is its name *with its definition*,
   and a defined type's is its name with its defining predicate. Two definitions can
   never be confused, so there is no theory table to corrupt and no ordering assumption.
   Defining the same name twice with different bodies gives two different constants (or
   types); the tests check that `c = T` and `c = F` cannot be joined.

   Identities are compared **exactly**, and fast. Comparing definitions structurally
   every time would re-walk every definition a constant depends on (deriving the natural
   numbers took 13.75 s that way). Instead each defined constant and type has an identity
   record; two records are first tested for being the same object, and if they are
   distinct but structurally equal they are linked (union-find), so the full comparison
   happens once per pair and every later comparison is a same-object test (0.074 s).
   Finding a record's representative links every record passed on the way straight to it
   (path compression), so a chain of links is walked at full length once; the
   representative found, and so every answer, is the same as without it.
   Capstan exposes no reference identity, so the kernel tests it directly: it sets a
   private field of one record to two different values in turn and checks whether the
   other record's field follows both, which only the same object can do. Nothing is
   assumed: every equality is decided exactly.

   The probe test briefly writes a private field and restores it, so it relies on no
   other code running kernel functions at the same moment. That holds by the language
   contract: Capstan has no threads (docs/F1-LANGUAGE-CONTRACT.md, section 10), and kernel
   records are opaque, so only kernel code can see the field. If Capstan gains
   concurrency, or exposes struct identity (docs/SPEC.md deliberately does not), this
   test must be replaced or the kernel serialised. The linking step only ever joins
   records that a full structural comparison has found equal, so it preserves equality
   as an equivalence relation; a wrong comparison would be wrong without it too.
4. **No axioms can be added.** The only axioms are the three standard ones, as functions
   with fixed statements. Definitions are conservative: the kernel checks that a
   definition is closed and that every type variable in its body occurs in its type,
   which blocks the known route to inconsistency in HOL.
5. **Every rule checks its premises** and returns `none` when they fail.

The kernel is the only trusted part. Everything built on it (derived rules, tactics,
decision procedures, the compiler proofs) can only produce theorems by calling these
functions, so a bug outside the kernel can make a proof fail but cannot make a false
theorem.

6. **Proof logging records, and changes nothing.** Each theorem has an optional `why`
   record of the rule that derived it and that rule's inputs, for replay by an
   independent checker. It is filled in only when the constant `K_LOG` is true (false by
   default), no rule reads it, and it is as private as the rest of the theorem: the
   tests check that clearing it or changing a record is refused (CAP-PRIVATE). The
   read-only `hol_why` and `hol_pf_*` accessors expose it to an untrusted serialiser. A
   record points to its premises' records, not to the premise theorems, so an intermediate
   theorem's statement is freed once nothing else holds it (replay re-derives every
   statement). `hol_seal` and `hol_seal_record` replace a record with a reference to a
   certificate the checker has already accepted; they change only the record, never a
   statement, and a type definition's theorems are not sealed. This is a change to the
   trusted kernel, made small so it can be reviewed on its own.

## Assumptions

The only assumptions are that **the Capstan compiler and runtime** compile and run the
kernel faithfully (see "What it does not give yet"), and that kernel code runs on one
thread, which the language contract guarantees today. There is no cryptographic or
probabilistic assumption.

## Evidence

- 24 kernel tests: 11 derivations (truth, symmetry, beta without capture, alpha-equivalence,
  eta, discharge, instantiation, a type definition, the axioms), 11 attempted unsound
  steps, each refused, and a chain of 300 copies of one constant, each still that constant
  and none a same-named constant with another definition.
- Mutation check: eleven deliberately planted soundness bugs were tried; ten are caught,
  among them every bug in the identity mechanism that can change a result (constants or
  types ignoring identity, a same-object test that always says yes, identity ignoring the
  definition, linking records that are not equal). The eleventh, checking only one of
  the two probe values, is an equivalent mutant: probes are always 0 between comparisons,
  so one value already decides identity exactly, and the second is defence in depth.
- The kernel compiles and runs under the native backend, with output identical to the C
  build.

## Independent replay

With `K_LOG` on, every theorem records how it was derived. `lib/hol/serialise.cap`
(untrusted) writes a theorem's proof as text: type definitions with their witness
theorems first, then definitions, then each step in dependency order, then the stated
conclusion and hypotheses. `lib/hol/replay.cap` checks it **without the kernel**: it
has its own de Bruijn terms, hash-consed so that structurally equal terms get the same
number (no identity records, probes or union-find), re-derives every step with its own
implementation of the ten rules, ETA and the axioms, accepts a definition only if it is
closed and its type variables occur in its type, accepts a type definition only from a
witness theorem it has already re-derived, and states the axioms with logical constants
whose definitions it builds itself. A bug in the kernel would therefore have to be matched
by the same bug in an unrelated implementation for a false theorem to pass both.

The file shares structure. Each type, term node and proof step is written once and
referred to by number, so a proof is linear in its distinct subterms rather than in their
unfolded size. To find shared nodes, the serialiser walks the kernel's raw de Bruijn
structure through a read-only view (`RawTm`, `raw_*`) and keeps a scratch number on each
term and type (`raw_mark`, `hol_ty_mark`). These are kernel changes, but they cannot
affect soundness: the view is opaque (constructing a `RawTm` or reaching its term is
refused with CAP-PRIVATE, and tested), exposes nothing that `hol_dest_*` does not already
reveal, and the kernel never reads the marks. A wrong mark can only corrupt the file. A corrupt
file is rejected, or, if it happens to be a right proof of something else, is caught by the
comparison of statements described below, which reads no mark.

**Names in the file.** A line is fields separated by single spaces, with no escaping, and the
checker's reader splits a line on spaces and drops empty fields. The kernel accepts any string as
the name of a variable or a type variable, and any non-empty string as the name of a constant, a
type or its abstraction and representation constants. The serialiser therefore writes a name only
if it reads back as itself: not empty, and with no space, control byte (0 to 31, so no tab,
newline or carriage return) or DEL (127). Bytes from 128 up are written as they are; the checker
compares names byte for byte. For any other name, of a variable, bound variable, type variable,
constant, type, instantiated type variable or certificate, it refuses the whole proof: the output
is one `!` line naming the name, which the checker rejects (the list keeps its length with bare `!`
lines, because callers advance the mark base by it), and `checkpoint` refuses such a
certificate name before writing anything. Until 9 December 2026 it wrote every name as it was.
Most such names made the checker reject the file, but a name with a space at either end was read
back without it: the kernel's variables ` x` and `x` are different, the checker read both as `x`,
and it accepted the proof of `( x = x) |- ( x = x)` as a proof of `(x = x) |- (x = x)`. What
the checker accepted was still a theorem it had derived itself, but it was not the kernel's
statement. No library uses such a name.
`lib/hol/replay_names_tests.cap` tries every kind of name with each such byte, and ordinary names
of every kind as the control.

**The checker's own reading of a line.** The serialiser's refusal is no longer what this rests on.
The checker rejects any line that is not its fields joined by single spaces: one that begins or
ends with a space, has two spaces together, or holds a control byte (0 to 31) or DEL (127)
anywhere. An empty line is rejected too (it was skipped until the change described under "Closed
terms" below, because a refused proof kept its length with empty lines; the serialiser now pads
with `!` lines), and a line whose first field is `!` is rejected with its own text as the reason,
made printable: a backslash doubled, and every byte outside 32 to 126 written as `\x` and two hex
digits, so a control byte in a forged file does not reach whoever prints the reason. A number is
read in one way: digits only, with no leading zero (`S 01 1 0 0 2` was read as step 1). The check
of the line is made once, where each line is first read (`line_shape` in `replay_lines`);
`fields()` is unchanged. So the reading is
one to one: a line the checker reads has at least one field, every field is non-empty and holds
only bytes 33 to 126 and 128 to 255, and the line is exactly those fields joined by single spaces.
Two different lines therefore never give the same fields, the same fields never come from two
different lines, and every name the checker takes from a file is one such field, byte for byte.
The file of the example above holds the line `M 2 v  x 1`, and the checker now rejects it itself,
given lines written by hand that no serialiser has seen (the same test file, with a hand-written
proof in the strict shape as the control). What this does not change: the statement the checker
compares the final theorem with is still the one the file states, and it is the serialiser that
writes it from the kernel's theorem. The section after the next is about that.

### Closed terms, one node per structure, and state no other file can change

An independent review on 9 December 2026 found three ways in which the checker was not what this
page said. All three were in `main`. None needed a kernel bug: each made the checker, alone, accept
or hold something it had not derived. They are fixed in `lib/hol/replay.cap`; the kernel is
unchanged. `lib/hol/replay_forge_tests.cap` has each as a hand-written file that is now rejected,
beside a control that differs in the one thing at fault and is accepted.

**Closed terms.** The checker never required a term to be closed. A file builds terms bottom-up,
so a bound variable (`M id b INDEX TYPE`) is a node before its binder is, with any index and any
type; only ETA, definition bodies and type predicates looked for a loose one. INST therefore took
a loose bound variable as the replacement for a variable, substitution put it under binders
without shifting, and those binders captured it. A 40-line file used this to prove `|- q` for a
free boolean `q`: from `|- (\y. (\z. v) c) = (\y. v)`, replacing `v` by `b 0` gave
`|- (\y. (\z. b0) c) = (\y. b0)`, in which the left `b0` belongs to `\z` and the right one to
`\y`, that is `(\y. c) = (\y. y)`. A second form of the same gap: a bound variable could have a
type other than its binder's, and REFL of such a term replayed.

What the checker does now:

- Every term node carries the set of its loose bound variables, each as an index and a type. The
  set is computed once, when the node is made, in the one function that makes nodes (`mk_tm`): a
  bound variable's set is itself; a combination's is the union of its parts'; an abstraction with
  binder type `B` is refused unless every pair of its body's set with index 0 has type `B`, and
  its set is the rest, each index one less. A variable or a constant has the empty set. `mk_tm`
  also refuses a combination whose type is not its function's range at an argument of the
  function's domain type, and an abstraction whose type is not its binder's type to its body's.
  Since substitution, instantiation, beta-reduction, abstraction and copying between tables all
  make their nodes through `mk_tm`, the set is right for every node however it came to be, and
  **in every node, every bound variable whose binder is inside the node has that binder's type.**
- A term is *closed* when its set is empty. A node with a loose bound variable may exist, as a
  part of a larger term, and that is all it can be: `file_closed` is how a term from the file
  enters anything but a larger term, and it gives nothing for a term that is not closed. It is
  used for the argument of REFL (rule 1), BETA (5), ASSUME (6) and ETA (14), the variable of ABS
  (4), both the variables and the replacements of INST (10), and the `C` and `H` lines; a
  definition body (`D`) is refused unless closed. The other rules take no term from the file:
  TRANS, MK_COMB, EQ_MP and DEDUCT (2, 3, 7, 8) use their premises only, INST_TYPE (9) takes types,
  rules 11 to 13 use an entry's body or predicate, 15 builds the axiom itself, and 16 copies a
  statement the checker already holds.
- Every theorem is checked as it is derived (`thm_bad`, called in `replay_lines` on the result of
  every step, which includes a statement brought in by name, and in `keep_thm` on every statement
  kept): its conclusion and each hypothesis must be a closed term of type `bool`, or the step is
  rejected. This does not rest on the rules being right.

**The invariant, and why it holds.** *Every term in a theorem, a definition entry or a type entry
that the checker holds is closed, and each of its bound variables has its binder's type.* The
second half follows from the first and the property of nodes above. For the first half, theorems
are covered directly by `thm_bad`. That check would be a way to reject right proofs if the rules
did not preserve closedness, so here is the argument that they do, rule by rule, assuming the
premises closed: REFL, ASSUME, BETA and ETA start from a closed file term; BETA replaces index 0
of the body of `(\x:B. b) a` by `a`, where `a` is closed (it is a part of a combination that is
closed, and a combination's set is the union of its parts') and of type `B` (the combination is
typed), and the body's only loose index is 0, at type `B`, so the result is closed and typed; ETA
builds `\x. t x` from a closed `t`. TRANS, MK_COMB, EQ_MP and DEDUCT build equations from the
sides of closed equations. ABS replaces a variable by index 0 in closed terms and puts the binder
on. INST_TYPE changes types only, in a bound variable and its binder alike. INST replaces
variables by closed terms, so nothing can be captured. A definition's theorem is its closed body;
a type definition's are built from its predicate, which is a part of the conclusion of a theorem
(closed) and is checked again; the axioms are built from variables. A statement copied from the
checker that keeps them is rebuilt node by node through `mk_tm` and checked again.

**One node per structure.** Equality of types and terms is equality of node numbers, so two
different structures must never share a node. A node is found by a text key, and the key of a type
was `kind|name|entry|arguments` with the name as written and no count of arguments. A name may
hold `|`, so `(ind, X)a` of type entry 1 and `(X)a|1` of entry 2 both had the key `4|a|1|2|X` and
were one node: the representation function of entry 1 could be applied to a value of the other
type. That was enough for a proof of `|- q` with no loose bound variable in it (110 lines, in the
tests): one type defined by a predicate true of every boolean, the other by a predicate true of
one value, and the shared node in one-to-one correspondence with both. (The sentence further down this page that the checker's nodes "are equal exactly when they
have the same kind, name, type, parts and entry" was therefore not true of types.) The keys are
now one to one:

| table | key | why two structures never share it |
|---|---|---|
| types (`mk_ty`) | kind, entry, number of arguments, each argument, then the name's length, `:` and the name, with `\|` between | the numbers are digits, so the first three are read up to their bars; the third says how many arguments follow; the name is the rest after its length |
| terms (`mk_tm`) | kind, type, index, the two parts, entry and binder type, then the name's length, `:` and the name | seven numbers, then the name as the rest. (The old key, with the name second, was already one to one because exactly six numbers followed it; it is written like the types' so one argument covers both) |
| sets of loose bound variables | each number followed by a comma | a list of numbers |
| certificates | the name itself | the whole key is the name |
| memo tables inside one operation | a node number, or `number:depth`, or `y`/`m`/`d` and a number | one or two numbers with a fixed separator or prefix |

Definition and type entries are not found by a key: a file's entry is the checker's entry when
their names and body (or names and predicate) are equal, compared field by field.

**State no other file can change.** `Replay`, the checker's state, and the theorems, entries and
nodes in it were ordinary exported structs, so any file that imported the checker could write to
them: after replaying `p |- p`, `st.cert_thms[0].hyps = new List<int>()` made it `|- p`, and a
later proof citing that certificate replayed. They are now `opaque` (docs/SPEC.md: only code in
the defining file can read, write or initialise an opaque struct's fields, or construct one), as
the kernel's `Thm` is, and so is `Checkpoint` in `lib/hol/checkpoint.cap`. What another file can
do with a checker is what `replay.cap` exports: `replay_new`, `replay_check`, `replay_cert`,
`replay_cert_keep`, `replay_statement`, and `replay_fields`, which splits a line and touches no
checker. The rule function, the node constructors and the rest, which were exported for tests
that no longer use them, are private. `Checkpoint` is read through `checkpoint_replay`,
`checkpoint_base`, `checkpoint_certs`, `checkpoint_lines`, `checkpoint_steps`, `checkpoint_kept`,
`checkpoint_failure_count` and `checkpoint_failure`; the one thing a caller can set is the mark
base (`checkpoint_set_base`), which only the untrusted serialiser reads. `tests/run.sh` checks
that reaching into any of these from another file, building a theorem, or calling a rule or a
node constructor is refused with CAP-PRIVATE, that every exported function of `replay.cap` is a
`replay_` function, and that neither file has a struct that is not opaque. A file that imports
the checker can still give it any lines and any names: what it cannot do is make it hold a
statement it did not derive.

**A type defined twice with different constants.** The kernel identifies a defined type by its
name and predicate. The checker, the proof format and the written statement (below) identify it
by its name, predicate and the names of its abstraction and representation constants. So if one
type is defined twice from the same witness with different constant names, the kernel has one
type with four constants and the checker cannot hold that. This is a false rejection only, and
the kernel is left as it is. The serialiser now refuses such a proof in words (a `!` line naming
the type and the constants) where it used to write the second pair with the first pair's entry,
which the checker rejected as an ill-formed node. No library defines a type twice.

### The theorem replay accepts is the kernel's theorem

The checker never sees the kernel's theorem. It re-derives the proof in the file and compares the
final theorem with the statement the file gives (its `C` and `H` lines), and the serialiser writes
the whole file. So the checker's "ok" means that the file's statement is a theorem the checker
derived itself. It does not mean that this is the statement of the kernel's theorem. Until
9 December 2026 this page called the serialiser untrusted without qualification, and the
serialiser's own header said that a mistake in it "can only make replay reject a proof". That was
not true: a serialiser that wrote a right proof of another theorem, or stated a theorem that the
proof derives on the way, had the checker accept it, and the kernel's theorem was then counted as
replayed although the checker had derived something else. (The name with a space above was a
case of this.) No false theorem could be accepted this way, since the checker derives what it
accepts; what could be wrong is which theorem had been checked.

The two are now tied together without the serialiser:

- **The checker writes out what it derived.** `replay_statement(checker, name)` in
  `lib/hol/replay.cap` writes the theorem recorded under a certificate's name: the final theorem
  it derived, from its own type and term nodes. It does not use the file's `C` and `H` lines.
- **The kernel's theorem is written out separately.** `thm_statement(th)` in
  `lib/hol/thm_stmt.cap` writes the theorem in the same form, reading it through the kernel's
  read-only views (`hol_concl`, `hol_hyp`, `raw_*`, `hol_ty_*`). It imports the kernel and
  nothing else, shares no code with the serialiser or the checker, and neither reads nor sets the
  serialiser's marks, nor reads proof records.
- **The caller compares the two byte for byte.** `checkpoint()` does so before it seals a theorem
  and refuses to seal if they differ; `replayed(checkpoint, th)` makes the comparison again for
  a sealed theorem, from the certificate name in its record; the replay tests make it for every
  theorem they replay, and `replay_slice_tests.cap` for the release theorems after the slice.

There are thus two paths from the theorem to the comparison, kernel theorem → `thm_statement`,
and kernel theorem → serialiser → file → checker's derivation → `replay_statement`, and the
serialiser is on one only. It cannot make them agree by what it writes in the `C` and `H`
lines, because neither side reads them; it can make them agree only by giving the checker a proof
from which the checker derives exactly the kernel's statement.

**The form.** Names are written as their length, a colon and their bytes; numbers as digits and a
colon.

| | |
|---|---|
| type | `V` name · `B` (bool) · `I` (ind) · `F` domain range · `Y` name abs rep predicate n args · `y` k n args |
| term | `v` name type · `b` index type · `p` name type · `D` name body type · `d` k type · `a` name type · `r` name type · `o` function argument · `l` binder-type body |
| statement | `S` n, then each of the n hypotheses and last the conclusion, each as its length, a colon and its term; the hypotheses in byte order |

A defined constant is written with its definition (`D`), and a defined type with the names of its
abstraction and representation constants and its predicate (`Y`), the first time each is met in a
term, and by its number in order of completion (`d`, `y`) after that. So a statement carries the
definition of everything it mentions, all the way down, once each, and its size is that of the
terms as trees plus each definition once. Each hypothesis and the conclusion starts afresh, so
each stands alone and the hypotheses can be put in byte order: the order in which the kernel or
the checker happens to hold them is not part of the statement. A binder has no name: as in the
kernel and the checker, a bound variable is its index, and here also its type.

**Why two different statements are never written alike.** Every item starts with a tag of its
own and then has a fixed number of parts, or says how many; a name says how long it is, so no
byte in a name (after the two changes above a name can hold any byte from 33 up but 127) can be
taken for anything else. A written term can therefore be read back in one way only. And each
node is written with everything that distinguishes it from another node. For the checker's
nodes, which are equal exactly when they have the same kind, name, type, parts and entry (for
types this was not so until the lookup keys were made one to one, see above): a
variable has its name and type; a bound variable its index and type; a primitive constant its
name and type; a defined constant its type and its entry's name and body; an abstraction or
representation constant its name and type, in which its type entry is written; a defined type its
entry's names and predicate and its arguments. A combination's or an abstraction's own type is
not written, so `replay_statement` checks it instead: it gives nothing (`""`) for a combination
whose type is not its function's range at that argument, an abstraction whose type is not its
binder's type to its body's, a bound variable with no binder or whose type is not its binder's,
or a constant that does not fit its entry. When this was written the checker accepted a few such
terms in a file (a bound variable could be given any type); it now refuses them where they are
read (see "Closed terms" above), so these refusals are a second check that is not expected to
fire. The kernel has no such term. `thm_statement` never gives `""`: when it cannot write a
statement (an unknown primitive type; a defined type with logging off, since the kernel keeps
the constants' names only on the type's definition theorem, which exists only then) it gives `!`
and the reason, which equals nothing the checker writes.

**What is trusted after this change, and what is not.** For "the kernel proved it" nothing
changes: the kernel alone. For "an independent checker re-derived exactly this theorem":

- trusted: `lib/hol/replay.cap` (the derivation, and now `replay_statement`); the kernel's
  read-only views, to report the theorem as it is; `lib/hol/thm_stmt.cap`, about 230 lines with its comments, to
  write it faithfully (if it left something out, a difference there would pass); the comparison
  itself, one line in `checkpoint()` and in `replayed()`, or in a test; and, as everywhere, the
  Capstan compiler and runtime;
- not trusted: `lib/hol/serialise.cap`. A mistake in it can make the checker reject a proof, or
  make the comparison fail; it cannot make a theorem count as replayed when the checker derived
  another. The rest of `lib/hol/checkpoint.cap` (which steps to keep, the bookkeeping) is in the
  same position.

A caller that takes the checker's "ok" alone, without the comparison (`replay_check`, or
`replay_cert` without `replay_statement`), has what it had before: the file's statement is a
theorem. The kept sub-proofs of a certificate (`name#step`) are not compared with anything in the
kernel, which keeps no theorem for an inner step; they do not need to be, since a later proof
that refers to one gets what the checker derived, and its own final theorem is compared.

`lib/hol/replay_bind_tests.cap` pins the written form of small theorems from both sides; checks,
for a name of every kind, that the checker's statement is the kernel's and that two of these
theorems are written alike exactly when the kernel says their statements are equal; checks
statements that print alike (a variable at two types, two constants of one name) and hypotheses
held in different orders; and has the negative test: the proof of `|- (p = p) = (p = p)`, altered
by hand so that its last lines state `p = p |- p = p`, which the same proof derives on the way,
is accepted by the checker and caught by the comparison, which shows it to be exactly that other
theorem. It also gives `checkpoint` a right proof of another theorem in place of the one
it was asked to seal: the checker accepts the proof and `checkpoint` refuses to seal.

`tests/run.sh` switches logging on in a copy of `lib/hol` and replays the proofs of `T`,
excluded middle (through the choice axiom), number induction (from the axiom of
infinity), the commutativity of addition, and the correctness theorems of the stack
compiler and the register compiler. It checks that a proof with one step's premises
swapped, and one with a wrong statement, are rejected, including for the stack compiler.

All five compiler theorems replay: the stack compiler (about 606,000 steps in about 30
seconds), the stack compiler with variables, the statement compiler, the register
compiler and the byte encoding of words. The first version of the file format, without
sharing, ran out of memory on the stack compiler.

### Replay library by library

The end-to-end slice is too large to hold in one proof record. It replays in stages
(`lib/hol/replay_slice_tests.cap`, RFC D5). After each library is built, every theorem its
theory keeps is written, re-derived by the checker and **sealed**: its record becomes a
reference to the checked certificate, so later proofs refer to it and its own records can be
freed. Inside each certificate, every step whose sub-proof has at least 2,000 steps (counting
a step already kept below it as one) is kept by the checker and sealed in place, so a helper
lemma that many theorems use is checked once rather than once per theorem.

- `lib/hol/checkpoint.cap` writes, checks, compares the statement the checker derived with the
  kernel's theorem (see above), and only then seals. Apart from that comparison it is untrusted.
- `lib/hol/seal_gen.cap` seals every theorem a theory struct holds, nested theories first.
  It is generated from the structs by `tools/hol_seal_gen.py`, and `tests/run.sh` checks
  that it is current.
- The checker (`replay_cert`) keeps only the statements it has accepted, with the
  definition and type entries. It re-derives each certificate in a fresh working table and
  copies what it needs into it, structure for structure. It accepts a reference only to a
  name it has itself checked, with exactly that statement.

Theorems 1 to 6 replay in about 17 minutes with a peak of 3.9 GB: 657 certificates, 4.7
million steps and 5,490 kept sub-proofs, none rejected. `tests/run.sh --full` (nightly and for
releases) runs this with a budget of 40 minutes and 6 GB, enforced by
`tests/hol_replay_budget.py`. Before these changes, building `cap_sem` with logging on was
killed above 6 GB: each record held its premise theorems, a theory's records were never freed,
and each certificate repeated the proofs of the helper lemmas it used.

The plan for proving native code correct for the `cap_sem.cap` subset, with the exact instruction templates read from `compiler/native.cap`, is in [E2E-SLICE.md](E2E-SLICE.md).

## Libraries built on it

None of these is trusted: each builds its theorems only through the kernel's rules, so
a bug in them can make a proof fail but cannot produce a false theorem. (Two such bugs
were found while writing them: each produced an equation with its sides swapped, and the
final check rejected it.)

| File | Contents |
|---|---|
| `lib/hol/bool.cap` | HOL Light's basic rules: SYM, AP_TERM, AP_THM, TRUTH, EQT_INTRO/ELIM, definition unfolding, GEN, SPEC, CONJ, CONJUNCT1/2, MP, DISCH, UNDISCH |
| `lib/hol/rewrite.cap` | matching (with types, under binders), instantiation through INST_TYPE and INST, depth rewriting with congruence and beta, a step budget so looping equations stop |
| `lib/hol/classical.cap` | disjunction, falsity, negation; **excluded middle derived from the choice axiom** (Diaconescu's argument, as in HOL Light); `|- !t. (t = T) \/ (t = F)` |
| `lib/hol/taut.cap` | a decision procedure: proves any propositional tautology by case analysis and evaluation; refuses non-tautologies |
| `lib/hol/parse.cap` | a parser for terms and types with type inference, so theorems are stated as text |
| `lib/hol/quant.cap` | EXISTS, CHOOSE, SELECT_RULE, double negation, NOT_FORALL |
| `lib/hol/arith.cap` | **arithmetic**: `+` and `*` defined from the recursion theorem (new_specification derived from choice); commutativity, associativity and distributivity proved by induction with rewriting, using **ordered rewriting** (commutativity applies only when it makes a term smaller in a structural term order: size first, then operator before argument) so sums and products reach a sorted normal form |
| `lib/hol/order.cap` | `<=`, `<`, `PRE` and `-` defined by recursion; boolean simplifications proved by the tautology checker; `0 <= n`, `n <= n`, `(SUC m <= SUC n) = (m <= n)`, `(n < n) = F`, `0 - n = 0`, `SUC m - SUC n = m - n`, `n - n = 0`, `(m + n) - n = m` |
| `lib/hol/lemmas.cap` | `(m <= n) = ?d. n = m + d` (the bridge from order to addition), transitivity, antisymmetry and totality of `<=`, `(m + n = 0) = (m = 0 /\ n = 0)`, left cancellation; uniqueness of quotient and remainder, so `m = q * n + r /\ r < n ==> DIV m n = q /\ MOD m n = r` |
| `lib/hol/word.cap` | The type `word64`, defined from `\n. n < EXP 2 64`; `w2n`, `n2w n = ABS (MOD n (EXP 2 64))`; `word_add`, `word_mul`, `word_neg` (two's complement) and `word_msb`; `w2n (n2w n) = MOD n (EXP 2 64)`, `n2w (w2n w) = w`, `(a = b) = (w2n a = w2n b)`, the numeric value of each operation, and commutativity |
| `lib/hol/wordlaws.cap` | For `~(n = 0)`: `MOD (q * n + r) n = MOD r n`, `MOD (MOD a n) n = MOD a n`, and reducing either operand of `+` or `*` first gives the same remainder; so `word_add` and `word_mul` are associative and `word_mul` distributes over `word_add` |
| `lib/hol/wordcmp.cap` | `word_lo` (unsigned `<`) and `word_lt` (signed `<`, by the sign bit): both irreflexive; they agree on words of the same sign; a negative word is below every non-negative one and never above it |
| `lib/hol/int.cap` | **The integers**, a new type: as in HOL Light, an integer is the equivalence class `INT_REL a b = \\x y. a + y = x + b` of the pair (a, b), standing for a - b, and `INT a b = ABS_int (INT_REL a b)`. `INT a b = INT c d <=> a + d = c + b`; every integer is some `INT a b`, with `int_p` and `int_q` choosing one. `int_add`, `int_neg`, `int_mul`, `int_sub`, `int_of_num`, `int_le` and `int_lt` (as `~int_le j i`) are defined on these and shown to compute on any representative (`int_add (INT a b) (INT c d) = INT (a + c) (b + d)`, `int_mul (INT a b) (INT c d) = INT (a * c + b * d) (a * d + b * c)`, `int_le (INT a b) (INT c d) = a + d <= c + b`, and `INT a b = int_sub (int_of_num a) (int_of_num b)`). Proved: + and * commutative and associative, 0 and 1 identities, additive inverse, both distributive laws, `i - i = 0`, `0 * i = 0`, negation of sums and products, `int_of_num` injective and preserving +, * and <=, and `int_le` a total order (reflexive, transitive, antisymmetric, total) with `i + h <= j + h <=> i <= j`. Each law reduces both sides to `INT` terms and proves an identity of natural numbers by normalising |
| `lib/hol/checked.cap` | Checked (trapping) signed arithmetic, stage 1. `word_sub a b = word_add a (word_neg b)`; the overflow rules by the sign bit, as the x86-64 overflow flag computes them (`add_ovf a b`: same signs, and the sum's sign differs; `sub_ovf a b`: different signs, and the difference's sign differs from `a`'s). `add_ovf` is symmetric; operands of opposite sign never overflow `+`, of the same sign never overflow `-`; `a - a` never traps; `a + 0 = a` and never traps. That each rule holds exactly when the true integer result is outside [-2^63, 2^63) is proved in `sval.cap` |
| `lib/hol/sval.cap` | **Checked arithmetic, stated with true integers.** `sval w` is the signed value of a word (`w2n w - 2^64` when the sign bit is set, else `w2n w`), and `in_range64 i` is `-(2^63) <= i < 2^63`. Every `sval` is in range and `sval` is injective; two in-range integers that differ by a multiple of 2^64 are equal. Addition: `add_ovf a b = ~in_range64 (sval a + sval b)`, so the sign-bit rule (the x86-64 overflow flag) is exactly overflow of the true sum, and `~add_ovf a b ==> sval (word_add a b) = sval a + sval b`. Subtraction: `(a - b) + b = a`, `sub_ovf a b = add_ovf (a - b) b`, and the same two theorems. Multiplication: `mul_ovf a b` is the true product out of range, and without it `sval (word_mul a b) = sval a * sval b`. The replay test re-derives the subtraction theorem, and through it the addition theorems, in the independent checker. Not yet: the production compiler's emitted overflow checks proved to implement these rules |
| `lib/hol/x64.cap` | **A first x86-64 model**, of the instructions `compiler/native.cap` emits for checked `+`, `-` and `*`: `add`/`sub`/`imul rax, rcx`, then `jno` over the overflow panic. The register file is `rf : num -> word64` with `UPD`; `X64_ADD d s rf = UPD d (word_add (rf d) (rf s)) rf`, likewise `X64_SUB` and `X64_IMUL`. The overflow flag is defined as the Intel manual describes it, by the true result: `OF_ADD a b = ~(sval a + sval b = sval (word_add a b))`, likewise `OF_SUB` and `OF_IMUL`. Proved: `OF_ADD = add_ovf`, `OF_SUB = sub_ovf`, `OF_IMUL = mul_ovf`, so the flag `jno` tests is exactly overflow of the true result; with it clear the destination's signed value is the true result; and every other register is unchanged. `tests/run.sh` checks that the native backend's bytes for checked `+`, `-` and `*` are exactly these instructions (`48 01 C8`, `48 29 C8`, `48 0F AF C1`, each followed by `0F 81`). Not yet: decoding those bytes in the logic, and the control flow of `jno` |
| `lib/hol/x64cmp.cap` | **Signed comparison by flags**, as `compiler/native.cap` compiles `<`, `<=` and `==`: `cmp rax, rcx` then `setl`, `setle` or `sete al` (`48 39 C8`, `0F 9C`/`9E`/`94 C0`). With the Intel definitions (`setl` is SF ≠ OF, `setle` ZF or SF ≠ OF, `sete` ZF, the flags of the difference), `SETL_C a b = sval a < sval b`, `SETLE_C a b = sval a <= sval b` and `SETE_C a b = (a = b)`: the true signed comparison even when the subtraction overflows. By the sign bits: with equal signs the subtraction cannot overflow and the difference's sign answers; with different signs the answer is the sign of `a`. Also: `word_msb w = sval w < 0`, `sval (n2w 0) = 0`, `(a - b = 0) = (a = b)`, and order laws for the integers |
| `lib/hol/x64atomic.cap` | **Atomic operations**, as `compiler/native.cap` writes them for the actor runtime: `lock cmpxchg [rdx], rcx` (`F0 48 0F B1 0A`), `lock xadd [rdx], rcx` (`F0 48 0F C1 0A`) and `xchg [rdx], rcx` (`48 87 0A`). What the word and the register hold afterwards, that no other word or register changes, that `cmpxchg` wrote exactly when `rax` keeps its value, and that two `xadd`s give the same word in either order. That each is one indivisible step for all processors, and what `mfence` orders, are assumed from the Intel manual. |
| `lib/hol/reach.cap` | **Reachable states** of any transition system: `REACH I R s` says that `s` has every property that the starting states `I` have and no step `R` loses. A starting state is reachable, so is what a step leads to, and an invariant holds in every reachable state |
| `lib/hol/actor_credits.cap` | **Actors: credits** (concurrency G2). An actor's credits are in links, in hand, with queued messages, with the message being handled, or retired, and every step moves some from one place to another. In every reachable state they sum to the mailbox's slots, no more messages wait than there are slots, and whoever holds a credit finds a slot free. The same law holds for reply and I/O slots, and, with one credit, says that an actor is queued once or run by one worker (G3) |
| `lib/hol/actor_copy.cap` | **Actors: messages** (G1). A copier that takes the nodes reached from the arguments one at a time, in any order, copies only the sender's, onto memory not in use, and never two onto one place. Between copies a field refers to another just when it did between the originals, so cycles and shared nodes stay as they were, and a copy refers only to copies and constants. If no heap refers into another before, none does after |
| `lib/hol/actor_hops.cap` | **Actors: coming to rest** (G4). If a handler sends at most `K` messages, each with fewer hops than what it handles, one event with `h` hops causes at most `COST h K` handlers |
| `lib/hol/actor_turns.cap` | **Actors: turns** (G3). An actor with `n` others before it in the queue is taken after at most `n` others, whatever is added meanwhile |
| `lib/hol/actor_replay.cap` | **Actors: replay** (G5). If each choice leads one way, the same choices from the same state give the same run |
| `lib/hol/x64m.cap` | **An x86-64 machine model** for the end-to-end slice (theorem 2 of [E2E-SLICE.md](E2E-SLICE.md)). The state has registers (numbered as `native.cap` numbers them), stack memory `word64 -> word64`, OF, SF and ZF, and a program counter into `code : num -> instruction`, through `MKST` and its accessors. There are 16 instructions as tagged tuples: `mov` (immediate, register, `[rbp + d]` both ways), `push`, `pop`, `add`, `sub`, `imul`, `cmp`, `setcc`+`movzx`, `test`, `jcc`, `jmp`, `ret`, and the panic call. `STEPM` runs one; `ret` and the panic step to themselves, and `RUNM n` runs `n`. Proved: the step rule of every instruction; push then pop gives back the value and `rsp`; and for each of `add`, `sub` and `imul`, the block `native.cap` emits (`op rax, rcx; jno L; panic`) reaches `L` with the true result in `rax` exactly when it is in range, leaving the other registers and the memory unchanged, and otherwise stops at the panic |
| `lib/hol/compile_e.cap` | **The model compiler for expressions** (theorem 3 of [E2E-SLICE.md](E2E-SLICE.md)), with what its correctness proof needs. `CE e k` is the instruction list `native.cap` emits for the `cap_sem` expression `e` at code index `k`: `mov rax, w`; `mov rax, [rbp + SLOT x]` with `SLOT x = -(16 + 8x)`; for `e1 op e2`, the code for `e1`, `push rax`, the code for `e2`, `mov rcx, rax`, `pop rax`, then `add`/`sub`/`imul rax, rcx; jno next; panic` or `cmp rax, rcx; setl`/`setle`/`sete`. `AT code k l` places a list in the code, with `AT code k (APPEND l l2) = AT code k l /\ AT code (k + LENGTH l) l2`. Proved: the compiler's equation for every expression form, and for literals and variables one step from `pc = k` reaches `k + 1` with `rax` holding the value (a variable's read from its slot) and nothing else changed. `cap_sem.cap`, `x64.cap`, `x64cmp.cap` and `x64m.cap` gain `_from` constructors so that one signed-value theory serves both. For the binary case: runs compose (`RUNM (a + b) = RUNM b o RUNM a`); `DEPTH e` and `VARS_LT e nv` by tree recursion; `PA j r`, the address of the j-th push below `r`, with its closed form `r - 8 (j + 1)` and its injectivity while the pushes fit in the address space; `SEP s d nv` (the slots are clear of the next `d` pushes) and `FR st s nv` (the frame holds the store), with how they weaken, shift down one push, and survive a push |
| `lib/hol/wordring.cap` | **Group laws for 64-bit words**, on the signed-value theory: `-u + u = 0`, cancellation on either side of `+` and on the left of `-`, `-(a + b) = -a + -b`, `(r - a) - b = r - (a + b)`, `n2w m + n2w n = n2w (m + n)`, and `n2w` injective below 2^64. Used for push addresses |
| `lib/hol/ce_correct.cap` | **Correctness of the model compiler for expressions** (theorem 4 of [E2E-SLICE.md](E2E-SLICE.md)). `CORR e`: if `CE e k` sits at `k`, the pc is `k`, `e`'s variables are below `nv`, the frame holds the store, the slots are clear of the next `DEPTH e` pushes and those fit in the address space, then some run reaches either, when `e` evaluates, `k + LENGTH (CE e k)` with `rax` holding the value, `rsp` and `rbp` as before and memory unchanged outside those pushes, or, when a checked operation overflows, the panic. Proved: `|- !tr. CORR tr`, by tree induction over every leaf and node, including labels that are none of the six operators (they compile and evaluate as `==`). The node case runs `e1`, `push rax`, `e2` (one push lower, so its pushes miss the saved value), `mov rcx, rax; pop rax` and the operator's block, using `x64m.cap`'s checked blocks and `x64cmp.cap`'s flag theorems |
| `lib/hol/fuel.cap` | **Fuel monotonicity** for `cap_sem`'s statement execution (for theorem 5 of [E2E-SLICE.md](E2E-SLICE.md)): `|- !n m s st. ~(FST (EXEC n s st) = 3) ==> EXEC (n + m) s st = EXEC n s st`, so a result that did not run out of fuel is the same with more. First for one `STEP` (`step_mono`: if `g2` agrees with `g` wherever `g` does not run out, `STEP g2` agrees with `STEP g` wherever `STEP g` does not), by cases on the statement's label and on the results `STEP` passes on; then by induction on the fuel |
| `lib/hol/compile_s.cap` | **The model compiler for statements** (theorem 3 of [E2E-SLICE.md](E2E-SLICE.md), with `compile_e.cap`). `CSX t b k` is the code for the tree `t` at index `k`, read as a statement (`b = 0`), as an `if`'s branch pair `s1; jmp end; s2` (`b = 1`), or as its first child (`b = 2`), so that an `if` reaches its branches' code although they are its grandchildren. Assignment is `e; mov [rbp + SLOT x], rax`; `if` is `e; test rax, rax; je else; s1; jmp end; else: s2`; `while` is `top: e; test; je end; s; jmp top`; `return` is `e; mov rsp, rbp; pop rbp; ret`. `OKS t b nv d`: built from the constructors, variables below `nv`, expression depth at most `d`. Proved: both on every constructor; trees are leaves or nodes; `word_neg` and slots are injective (while `16 + 8 nv < 2^64`); `MFR` (memory outside the slots and pushes kept) with reflexivity and transitivity; the `test`/`je`, `jmp` and `store` steps |
| `lib/hol/cs_correct.cap` | **Correctness of the model compiler for statements** (theorem 5 of [E2E-SLICE.md](E2E-SLICE.md)): `|- !n. SC n`. For every well-formed statement `t`, from code placed at `k`, pc `k`, a frame holding the store, slots clear of `d` pushes and everything fitting in the address space, some run reaches, when `EXEC n t st` ends normally, `k + LENGTH (CSX t 0 k)` with the new store in the frame, `rsp` and `rbp` kept and `MFR`; when it returns, the epilogue with the value in `rax`; when a check fails, the panic. By induction on the fuel, with cases on the statement: assignment and `return` use theorem 4 for their expression; sequencing, `if` and `while` the induction hypothesis (`while` for the loop itself after `jmp top`); a malformed tree contradicts `OKS` |
| `lib/hol/fn_frame.cap` | **The function frame** for theorem 6 of [E2E-SLICE.md](E2E-SLICE.md): `native.cap`'s prologue for an int-only function (`push rbp; mov rbp, rsp; push desc; mov r11, data; cmp rsp, [r11 + lim]; jb so; sub rsp, 8 nv; nop`) and epilogue (`mov rsp, rbp; pop rbp; ret`, after `mov rax, 0` at the end of the body), run on the machine model by a straight-line runner that keeps each state flat. Proved: the prologue reaches the body with `rbp = R - 8` and `rsp = R - 16 - 8 nv`, the caller's `rbp` and the descriptor pushed, or reaches the stack-overflow stop when the limit check fails; the epilogue in both forms; and every frame address as a push address below the entry `rsp` (`PA 0 R` the saved `rbp`, `PA (x + 2) R` slot `x`, the body's pushes after them) |
| `lib/hol/fn_correct.cap` | **Correctness of the model compiler for a function** (theorem 6 of [E2E-SLICE.md](E2E-SLICE.md)). `FNC` is the code `native.cap` emits for an int-only function: prologue, the body's `CSX`, `mov rax, 0` and the epilogue. Proved (`fn_ok`): entered with `rsp = R` and `rbp = B` and the limit check passing, for every fuel `n` and the store `st0` the slots hold, the code reaches `ret` with `rax` holding the returned value (0 when the body ends), `rsp = R`, `rbp = B` and memory outside the frame unchanged, or reaches the panic, as `EXEC n t st0` says; and (`fn_ovf`) with the check failing, the stack-overflow stop. From theorem 5, with `SEP` and `FR` established at the body's start |
| `lib/hol/ccam.cap`, `lib/hol/ccam_lower.cap` | **`cap_sem` related to CCAM v0.1 by proof, first part** ([CCAM-CORRESPONDENCE.md](CCAM-CORRESPONDENCE.md), RFC §22 D3). `ccam.cap` is a model of the single-frame scalar fragment of CCAM v0.1 (typed registers that start uninitialised, `const_i`, `const_b`, `move`, `add_i`, `sub_i`, `mul_i`, `eq_i`, `lt_i`, `not_b`, `jump`, `branch`, `ret`, `ret_void`, `trap`, the step limit and the trap codes), written from CCAM.md and following the reference evaluator's order of checks; `div_i`, `rem_i` and `call` are not modelled. Proved: the step rule of every instruction, the state after each instruction whose checks pass, that a stopped machine stays stopped, and run composition. `ccam_lower.cap` lowers integer expressions as `verification/ccam_lowering.cap` does (a fresh register for every sub-expression) and proves `sim`: after exactly `LN e` steps the machine is running at the next instruction with `e`'s value in its result register and every lower register unchanged, or has stopped with `integer_overflow` when `EVAL` stops. By tree induction; replayed by the independent checker (`replay_ccam_tests.cap`, in `tests/run.sh --full`). Not yet: comparisons, statements, the function, and the tie to the production lowering |
| `lib/hol/manifest.cap`, `lib/hol/key_theorems.cap` | **The key-theorem manifest** ([KEY-THEOREMS.md](KEY-THEOREMS.md), RFC §22 D4). It lists the release theorems and computes each one's specification closure: the statement, its hypotheses, and every defined type and constant it reaches, with its definition, in dependency order. The closures are pinned in the generated `key_theorems.cap` (`tools/hol_key_theorems.py`), and `kt_check` compares them in `fn_correct`'s tests and after the replay. Uses only the kernel's read-only views and sets no marks. Untrusted |
| `lib/hol/e2e_model.cap` | **The model compiler's code for a function, proved and encoded**, for theorem 7 of [E2E-SLICE.md](E2E-SLICE.md). Given a function's `cap_sem` tree (from `tools/e2e_tree.cap`), proves `|- FNC desc data lim so nv tree 0 = [instructions]` by unfolding `FNC`, then each `CE`/`CSX` sub-tree once with its position `k` a variable, instantiated where it occurs and substituted along the list by congruence; encodes the list as `native.cap` does, leaving `??` for the values the model keeps open. Used by `tests/native/e2e_tv.py`, which compares the result with `native.cap`'s bytes |
| `lib/hol/arith_dp.cap` | **A decision procedure for linear arithmetic over `num`**, producing proofs. `arith_prove(dp, goal)` proves goals `H1 ==> ... ==> C` whose hypotheses are conjunctions of `s <= t`, `s < t`, `s = t`, `~(s <= t)` and `~(s < t)`, and whose conclusion is one such atom (or `F`), over linear terms: numerals, `SUC`, `+`, numeral multiples, and anything else (`x * y`, `MOD`, `DIV`, `EXP 2 64`, `w2n w`) as an opaque atom. The negated conclusion and the hypotheses become `L <= R`; Fourier-Motzkin elimination outside the logic, using that every atom is at least 0, finds non-negative multipliers; the logic replays that certificate (adding the facts with `le_add2`, proving the resulting identity by normalisation, cancelling, refuting `SUC n = 0`). The search is untrusted: a bug in it can make the procedure fail but never prove a false statement. It is complete for goals whose negation is infeasible over the rationals once `s < t` is read as `s + 1 <= t`; it does not use further integrality, disjunctions, quantifiers or nonlinear facts. The tests include the inequalities `sval.cap` proved by hand, and false goals that must be refused; the replay test re-derives one of its theorems independently |
| `lib/hol/cap_sem.cap` | **A formal semantics for a first Capstan subset**, from `docs/SPEC.md` (Types, Statements, Expressions): `int` variables in a store `st : num -> word64`, literals, checked `+ - *`, `< <= ==`, assignment, sequencing, `if`/`else`, `while` and `return`. Programs are data, trees with labels `(tag, (variable, literal))` (`LIT`, `VAR`, `ADDE`, `SUBE`, `MULE`, `LTE`, `LEE`, `EQE`; `SKIP`, `ASSIGN`, `SEQ`, `IF`, `WHILE`, `RETURN`). `EVAL e st : bool # word64` (by tree recursion; left operand first; `F` means the program stops) defines a checked operation by the true integer result, `CHK i w = if in_range64 i then (T, w) else (F, n2w 0)` with `ADDE` giving `CHK (sval v1 + sval v2) (word_add v1 v2)`; a comparison gives 1 or 0 and a condition holds when it is not 0. `EXEC n s st` runs a statement with fuel `n` (by recursion on `n`) to `(status, (store, value))`: 0 normal, 1 returned, 2 stopped by a failed check, 3 out of fuel. Proved: the evaluation rule of every expression form and the execution rule of every statement form, read off the definitions; the store update laws; checked `+` of two literals is the true sum when in range (and `sval` of the word is that sum) and otherwise stops; and `while (x0 < x1) { x0 = x1; }` from a store with `x0 < x1` runs one iteration and ends with `x0 = x1`. `EXEC` is a function, so the semantics is deterministic. Not yet: fuel monotonicity (more fuel never changes a result that did not run out), `for`, functions, and other types. Not yet replayed independently: with proof logging on, building this theory needs more than the 7 GB available, so logging memory has to come down first |
| `lib/hol/list.cap` | The type `list`, with a list represented as a function from positions to `(\x. x = a)` (or `(\x. F)` past the end), so no conditional or pair surjectivity is needed; `NIL`, `CONS`, `~(NIL = CONS h l)`, `(CONS h1 l1 = CONS h2 l2) = (h1 = h2 /\ l1 = l2)`, and list induction (by induction on the length of the representing function) |
| `lib/hol/listrec.cap` | Primitive recursion on lists, `!e f. ?fn. fn NIL = e /\ !h t. fn (CONS h t) = f (fn t) h t` (by the least relation, as for numbers); `LENGTH` and `APPEND` specified by it; `APPEND l NIL = l` and `LENGTH (APPEND l m) = LENGTH l + LENGTH m` by list induction |
| `lib/hol/cond.cap` | `COND` (defined by choice, as in HOL Light) with `COND T u v = u`, `COND F u v = v` and `COND t u u = u`; pair surjectivity `p = (FST p, SND p)` |
| `lib/hol/tree.cap` | Binary trees with labels: a tree is a function from paths (`bool list`) to `(\x. x = a)` or `(\x. F)`, of depth at most n by `TREE_N n` (specified by number recursion); `LEAF` and `NODE`, each tree's root label, `~(LEAF a = NODE c t1 t2)`, injectivity of both, and tree induction (by number induction on the depth) |
| `lib/hol/treerec.cap` | Primitive recursion on trees, `!lf nf. ?fn. (!a. fn (LEAF a) = lf a) /\ (!c t1 t2. fn (NODE c t1 t2) = nf (fn t1) (fn t2) c t1 t2)`, by the least relation |
| `lib/hol/expr.cap` | Expressions over 64-bit words as trees with `num # word64` labels (`CONST`, `ADD`, `MUL`); `eval` by tree recursion, with `eval (ADD e1 e2) = word_add (eval e1) (eval e2)` and likewise for `CONST` and `MUL`; everything built over one number theory (`list_theory_from`, `tree_theory_from`, `tree_rec_from`) |
| `lib/hol/stack.cap` | A first verified compiler. `HD`, `TL`, `APPEND` associativity; a stack machine (`PUSH`, `IADD`, `IMUL`, `STEP`, and `EXEC` by list recursion); `compile` by tree recursion; and `!e k s. EXEC (APPEND (compile e) k) s = EXEC k (CONS (eval e) s)` by tree induction |
| `lib/hol/stackv.cap` | The compiler with variables read from an environment `en : word64 -> word64`: `VAR`, `EVALV`, a `LOAD` instruction, `STEPV`, `EXECV` and `compilev`, with `!e en k s. EXECV (APPEND (compilev e) k) en s = EXECV k en (CONS (EVALV e en) s)` |
| `lib/hol/stmt.cap` | Programs as lists of assignments over a store: `UPDATE`, `RUN` by list recursion; a machine `EXECS` with a store and a `STORE` instruction; `compiles`; and `!prog en s. EXECS (compiles prog) en s = RUN prog en` by list induction |
| `lib/hol/authority.cap` | Schooner's start plan ([RFC](../schooner/RFC-schooner-robot.md) §6.1): authority as a relation between programs, objects, badges and rights; `STEP`, `REACH`, and by induction on reachability, a system in which no role allows a power (granting, making objects, filling tables, configuring threads) stays within its roles for ever, and only the program allowed a right to an object can ever hold it. `authority_kernel.cap` carries it to the kernel's operations |
| `lib/hol/authority_kernel.cap` | The operations of `kernel/helm/objects.cap`, as `tools/hol_kernel_ops.py` reads them from its source (`kernel_ops.cap`), are steps of `authority.cap`: from a sound state in which nobody holds a power, a capability that does not work never works again, and nobody holds more than copies of what they held. So a started system stays within its plan for any number of operations. Relies on the tool's reading (tested against the running kernel, `tests/helm/kernel_ops.py`) and says nothing of compiled code |
| `lib/hol/plan_start.cap` | Every system that `kernel/helm/plan.cap` starts, whatever its plan, is in a state `authority_kernel.cap` is about and within its programs' roles, so it stays within them; only the motion gate can ever send to the motor driver, and a robot starts with its safety parts connected. The check a system must pass is read from the source by `tools/hol_plan_check.py` (`plan_check.cap`), which refuses a source with another way to start. Relies on that reading (tested against the running code, `tests/helm/plan_check.py`) |
| `lib/hol/motion_gate.cap` | From any state that a robot's motion gate (`kernel/robot/motion_gate.cap`) can reach and that is not running, whatever is asked of it short of a reset, it tells a motor to have no power, or, within the stop time of at most ten seconds, to halt or be lowered within the limits for a person near. A reset starts it only once the stop time has passed. Each operation is read from the source by `tools/hol_gate_ops.py` (`gate_ops.cap`), which refuses a source with another way to drive a motor. Relies on that reading (tested against the running gate, `tests/helm/gate_check.py`) and says nothing of compiled code |
| `lib/hol/mine_clearance.cap` | Mine Clearance (`kernel/robot/mine_clearance.cap`) keeps the ground round a find closed: from any state it can reach, whatever is asked of it, until a person says that a find is dealt with it accepts no order for a place within 500 mm of it once the robot has been that far away, and none lower than 50 mm once the blade has left the ground; and a robot that has handed a find over does not start again. Each operation is read from the source by `tools/hol_clearance_ops.py` (`clearance_ops.cap`), which refuses a source in which an order could reach the gate without being judged. Relies on that reading (tested against the running module, `tests/helm/clearance_check.py`) and on the module's own geometry, and says nothing of compiled code |
| `lib/hol/storage.cap` | The areas of Schooner's storage (`kernel/storage/areas.cap`) never meet: every word that is read, written or erased for a program is on the chip, past the two sectors that say who owns which area, and in that program's own area, whatever it asks for. Where an area lies is read from the source by `tools/hol_storage_check.py` (`storage_ops.cap`), which refuses a source in which the chip is reached for an area in another way. Relies on that reading, and says nothing of compiled code |
| `lib/hol/power_cut.cap` | A power cut never spoils a save in Schooner's storage: after any number of steps, each of them done or cut off, some save that was asked for is there whole, never an older one than the last finished, and it is the one that the source takes when it starts again. The order of the steps is read from `kernel/storage/areas.cap` by `tools/hol_storage_check.py`. Relies on that reading, and on the chip: a cut changes only the word or sector that was being changed, what it says is there to stay is, and a sector whose erasing was cut off does not begin with the mark by chance. Says nothing of a damaged chip, or of compiled code |
| `lib/hol/facts.cap` | Finds a rule's premises among known facts by matching, and proves what follows from facts by propositional reasoning |
| `lib/hol/regs.cap` | A register machine (register file `num -> word64`; `RMOVI`, `RMOVV`, `RADD`, `RMUL`; `STEPR`, `EXECR`) and a compiler `compr e d` that puts the value in register `d` using registers `d` and above as scratch: `EXECR (compr e d) en rf d = EVALV e en`, and every register below `d` is preserved |
| `lib/hol/bytes.cap` | The arithmetic of digits (`MOD v (bs * nn) = MOD v bs + bs * MOD (DIV v bs) nn` for nonzero `bs` and `nn`, monotonicity of `*`, nonzero products and powers); little-endian bytes `LEN` and their value `UNLE`, with `UNLE (LEN n v) = MOD v (EXP 256 n)` and `UNLE (LEN 8 (w2n w)) = w2n w` |
| `lib/hol/bits.cap` | Bits, the first layer of the proofs about Seachest's cryptography ([HOL-CRYPTO.md](HOL-CRYPTO.md)): `ODD`, and `BITW k f a b`, the low `k` bits of `a` and `b` combined bit by bit with `f`, by recursion on `k`; the numeral rules for `ODD` and `DIV _ 2`, `BITW k f a b < 2^k`, and `bitw_eval`, which proves `BITW k f a b = v` on numerals by inference (no numeral arithmetic, and rewriting only for `f`'s four-row truth table), from `MOD _ 2` on numerals and `1 + 2 * n = BIT1 n`, `0 + 2 * n = BIT0 n` |
| `lib/hol/word32.cap` | 32-bit words, the second layer of the proofs about Seachest's cryptography: `AND32`, `OR32`, `XOR32`, `NOT32` (by `BITW 32`), `SHR`, `SHL`, `ROTR` (FIPS 180-4's OR of the two shifts) and `ADD32`; all but `SHR` below `2^32` for any arguments; numeral evaluation of `<`, `DIV`, `MOD` and `-`, and of the operations applied to numerals, nested, by inference from the proved powers-of-two steps for `DIV`, `MOD` and `*` by `EXP 2 n` |
| `lib/hol/sha256_spec.cap` | SHA-256's functions and constants, the start of the third layer of the proofs about Seachest's cryptography ([HOL-CRYPTO.md](HOL-CRYPTO.md)): `CH`, `MAJ`, `BSIG0`, `BSIG1`, `SSIG0` and `SSIG1` over the 32-bit word operations as FIPS 180-4 §4.1.2 defines them, and the tables `K256` (§4.2.2) and `H256` (§5.3.3) as tries on the index's bits; `sha_fn` proves a function's value on numerals and `sha_const` a table entry, all 64 round constants and 8 initial words checked |
| `lib/hol/sha256_compress.cap` | SHA-256's message schedule and compression function (FIPS 180-4 §6.2.2), the rest of the third layer bar padding ([HOL-CRYPTO.md](HOL-CRYPTO.md)): `WSCHED` (the schedule built a word at a time, by recursion), `W256`, `T1_256`, `T2_256`, `ROUND256`, `ROUNDS256` (by recursion on the number of rounds), `COMPRESS256` and `IV256`, over blocks as functions `num -> num` and working variables as 8-tuples; proved for every block: `t < 16 ==> W256 M t = M t` and `n < 48 ==> W256 M (16 + n) = ADD32 (ADD32 (ADD32 (SSIG1 (W256 M (14 + n))) (W256 M (9 + n))) (SSIG0 (W256 M (1 + n)))) (W256 M n)`, the round and the compression on explicit working variables, and `IV256`'s eight words; `sha_schedule`, `sha_rounds` and `sha_compress` prove their values on a block of numerals, and `COMPRESS256 block IV256 = digest` for the block of FIPS 180-4's "abc" is a theorem (`lib/hol/sha256_kat_tests.cap`) |
| `lib/hol/numeral.cap` | **binary numerals** as in HOL Light (`BIT0 n = n + n`, `BIT1 n = SUC (n + n)`); the parser reads decimal literals of any size; rewrite rules for `SUC`, `+`, `*` and `EXP` on numerals, each proved, so `2 + 2 = 4`, `7 * 6 = 42` and `EXP 2 64 = 18446744073709551616` are proved by rewriting, and wrong values are not |
| `lib/hol/exp.cap` | `1`, `EXP` by recursion, `m * 1 = m`, left commutativity of `*`, `m EXP (a + b) = m EXP a * m EXP b`, `(m * n) EXP k = m EXP k * n EXP k` |
| `lib/hol/div.cap` | **division with remainder**: `!n. ~(n = 0) ==> !m. ?q r. m = q * n + r /\ r < n` by induction; `DIV` and `MOD` defined by choice with `m = DIV m n * n + MOD m n` and `MOD m n < n`; case analysis on numbers and `(m <= n) = (m = n \/ m < n)` |
| `lib/hol/pairs.cap` | **pairs**, as in HOL Light: `(x,y)` represented by `\a b. a = x /\ b = y`, the type `prod`, and `((x,y) = (a,b)) = (x = a /\ y = b)`, `FST (x,y) = x`, `SND (x,y) = y` |
| `lib/hol/nums.cap` | **the natural numbers**, built from the axiom of infinity as in HOL Light: the type `num`, `0`, `SUC`, and, with no hypotheses, `~(SUC n = 0)`, `SUC m = SUC n ==> m = n`, induction, and the **primitive recursion theorem** `!e f. ?fn. fn 0 = e /\ !n. fn (SUC n) = f (fn n) n` |

## What it does not give yet

- **It is not itself proved.** The tests and the reasons above are an argument, not a
  proof. The established remedy, as for Candle, is to verify the kernel's soundness
  against a model of HOL's semantics, and to cross-check: export proofs to an
  independent checker (Lean or HOL4) in CI. Until then the kernel is trusted on
  inspection, like HOL Light's.
- **Circularity.** The kernel is compiled by the Capstan compiler, which it will later be
  used to prove. The independent cross-check is what breaks that circle.
- **Most of the compiler proof is still to come.** The libraries, a semantics for a first
  Capstan subset and the model compiler's correctness for expressions, statements and int-only functions are
  proved; calls, other types, memory and the collector, the link to the
  production code (by proof-producing translation, RFC §22 D2) and the lowering from
  source to CCAM are not. That is where the years of option A lie.
- **Planned remedies** (RFC §22): the kernel's soundness proved against a semantics of
  HOL, as Candle did (D6); the compiler bootstrapped inside the logic (D7); and replay
  of every release theorem within CI resources before the proofs grow (D5).
