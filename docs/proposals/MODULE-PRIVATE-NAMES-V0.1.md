# Module-scoped private names v0.1

**Status:** implemented on branch `lane/language/module-private`, with David's answers to
section 7: (1) a module's identity is a hash of its path from the start; (2) a private name may
not hide a visible export; (3) `CAP-PRIVATE` stays the code for uses of another module's private
name; (4) the `lib/std` export audit belongs to the standard-library work. Where the
implementation differs from this text, `docs/SPEC.md` ("A private name belongs to its file") and
`compiler/checker.cap` ("module-scoped private names") are the reference: only a private name
declared in more than one file is respelled (so a program whose names were unique compiles to
exactly what it did before); the respelling happens in the visibility pass rather than a new one;
a use of another file's private name keeps today's `CAP-PRIVATE` message; and since exports are
visible in every file of a program, a private name may not hide an export of *any* file.
**Parent:** [V0.5 design, section 6](../V0.5-DESIGN.md) (module visibility), `docs/SPEC.md` ("Module visibility", "Top-level names are unique across the whole program")
**Repository snapshot:** branch `lane/language/visibility-exposure`, stacked on pull request #1012

## 1. The problem

A file is a module, and a top-level declaration is private to its file unless it is `export`ed.
Privacy today limits who may *refer* to a name; it does not limit who may *declare* it. All
top-level names (structs, enums, interfaces, functions, constants, policies; generic or not;
exported or private) share one namespace for the whole program, and a second declaration of a name
is refused (`'helper' is declared more than once ... top-level names are unique across the whole
program, private ones included`).

So a private name is still part of a library's interface. Adding `int helper(int x)` or
`const int limit = 5;` to a library, both private, breaks every program that declares a top-level
`helper` or `limit` of its own, in a file its author has never read. The larger the standard
library and the dependency graph, the more often this will happen, and the usual defence
(prefixing every private name with the module's name) gives up what `private` is for.

What already works, and stays: a *local* name (a parameter, a local variable, a closure parameter,
a `let` name, a pattern binding) and a type parameter hide another file's private name (this
branch). A local named like another file's private constant is renamed internally
(`limit$local`) because the checker's later analyses know constants by name; with this proposal
that renaming is no longer needed (section 3.1).

## 2. The proposal

A private top-level declaration is invisible outside its file and may be redeclared elsewhere.

- Each file has its own scope of private names. Exported names stay in one program-wide scope.
- In a file, a name means: the file's own declaration (private or exported) if there is one;
  otherwise the exported declaration of that name in the program, if a file this one imports
  (directly or through other imports, as today) declares it; otherwise nothing.
- Two declarations of one name are an error only if they are in the same file, or both exported.
- A file may not declare (privately) a name that it can also see as an export: that would make the
  meaning of a name depend on which declaration the reader noticed. The error names both
  declarations. This keeps the property the unique-names rule was introduced for: in any one
  file, a name always means one declaration, and a call cannot be checked against one declaration
  and run another.
- Methods follow their struct (`Struct__method` is as visible as `Struct`). Impls are not named
  and are unaffected, but coherence needs care (section 5).
- The rule "an exported declaration exposes no private type" and the use-site checks are
  unchanged; they are what makes two unrelated private `Vault`s in two files safe to tell apart
  only by file.

Non-goals: qualified names (`lib.helper`), selective or renaming imports, re-exports, nested
modules, and privacy narrower than a file. Each could be built on this later; none is needed to
remove the breakage.

## 3. What changes

### 3.1 Name resolution (compiler/checker.cap)

Today every pass finds declarations by bare name in program-wide maps: the visibility table
(`named`), `Mono.gstructs`/`gfns`/`decl_of`/`ifaces`, and `Checker.structs`/`enums`/`fns`/
`consts`/`const_types`/`policies`, as well as `Rg.consts` in `ranges.cap` and both backends.
There are several hundred lookups, and the taint, range and injection analyses assume a name is a
declaration.

The proposed design keeps all of that by resolving once, early, into *unique internal names*:

1. A new pass, `resolve_names()`, runs first in `check_program()` (before the reserved-name,
   uniqueness and visibility passes; it absorbs `check_unique_names()` and the name half of
   `check_visibility()`). It builds, per file, the table of private declarations, and one table of
   exports.
2. It gives every private declaration a program-unique internal name, `name$m<file index>` (for
   example `helper$m3`), and leaves exported declarations and the entry file's `main` as they are.
3. It rewrites every reference (types in `Type.name`, calls, `new`, constant and enum references,
   `authorize`/`protected`/`Grant<...>`, routes, bounds, impl headers, `lock_order`, `access`
   blocks) to the internal name of the declaration it resolves to, using the same scope walk the
   visibility pass uses now (locals and type parameters first).
4. Everything after it is unchanged: one map per kind, keyed by a name that is unique.
   `visible_from()` then holds by construction for names (a private internal name can only have
   been written into a reference in its own file); the exposure rule and `private_elsewhere()`
   stay as the checks on *types of values*.

This is the same device the compiler already uses for generics (`Box$int`), closures and impls:
a declaration the program did not name directly gets a `$` name that no source can write.
It removes the `name$local` renaming, because a private constant of another file is no longer
called `limit` in this file's world at all (CAP-SHADOW then applies only to constants the file can
see, which is the rule the SPEC already states).

Method names: `Struct__method` becomes `Struct$m3__method` for a private struct. The checks that
recognise a method by `self` and the `Struct__` prefix (`method_struct()`, the generic-method test
in `instantiate_struct()`) work on internal names and need no change, but every place that
*builds* `x + "__" + y` from a type name already holds the internal name, so it agrees.

Display: `MonoResult.display` (applied by `display_names()` to every diagnostic) gains
`helper$m3 -> helper`. Where two declarations with the same written name appear in one message
the file is added (`helper (lib/a.cap)`).

### 3.2 Generated C and native names

- C backend: `cn()` already maps any name with `$` to a valid, collision-free identifier (`0`,
  `_` doubled, `$` as `_S`), so `fn_0helper_Sm3`, `S_0Vault_Sm3` and so on need no change to
  `cn()`. Constants are emitted as `"g_" + e.s` without `cn()` today (`codegen.cap`, `N_VAR`); that
  one site, its definition site and assignment site must go through `cn()`. Generated C for
  programs without private top-level declarations in imported files would be byte-identical only
  if private names in the *entry* file were also left alone; they cannot be (two files may now
  both declare `helper`), so generated C changes for every program with a private declaration.
  The conformance suite compares behaviour, not C text; the fixpoint check compares the compiler
  with itself; neither pins the spelling. Reproducible builds need the file index to be stable:
  it is the import order, which is already deterministic.
- Native backend: `native.cap` keeps names and resolves labels through `fn_label(g, name)`, so
  internal names work unchanged, and its emitted bytes for a given program do not depend on
  function names. The symbol map (`native_symbol_map()`) would list internal names; it should
  list display names with the file. `tests/native/e2e_tv.py` and the proofs pin the emitter, not
  names; this must be confirmed by running them, and `native.cap` itself should not need an edit.
- A file-index suffix is not stable across programs (the same library file is `m3` in one program
  and `m5` in another). Nothing links separately compiled Capstan objects today, so nothing
  depends on it. If separate compilation arrives, the suffix must become a stable module identity
  (a hash of the normalised import path); the proposal should adopt that from the start if the
  cost is acceptable (longer C names, no other effect).

### 3.3 The std import root

`import std "utf8";` loads `lib/std/utf8.cap`; standard-library modules import each other the same
way, and their declarations join the same flat namespace as the program's. Today that means every
private helper in `lib/std` is a name no program may declare, and adding one is a breaking change
to the standard library. With this proposal only exports are shared, so the std root needs:

- an audit of `lib/std/*.cap`: every declaration is either `export` (part of the documented API,
  listed in the module's reference) or private; and
- a decision on exported names. They remain flat and program-wide: `import std "text";` and a
  user's own exported `trim` would still collide, but only if the user's file imports `text`
  (rule 2 above resolves by what the file imports) or both are exported. A file that does not
  import a module is not affected by that module's exports unless it exports the same name
  itself. Qualified access (`text.trim`) is the long-term answer and is out of scope.

Seachest's embedded copy (`compiler/seachest_embed.cap`, `lib/seachest/`) keeps its own stricter
boundary (only `api.cap` is visible) and its pinned file hashes. Its internals are found by bare
name from code generation (the hash and password builtins); those lookups must use the internal
names, which requires its file indices to be known to the backends. Simplest: Seachest's files are
exempt from renaming (they are pinned and their names are already unique by prefix), as they are
exempt from `visible_from()` today.

### 3.4 Diagnostics

- "declared more than once" is reported only for two declarations in one file or two exports;
  new: "'helper' is declared here and is also visible as an export of lib/a.cap".
- `unknown function 'helper'` gains a hint when a private declaration of that name exists in an
  imported file: "(lib/a.cap has a private 'helper'; mark it `export` to use it here)". This
  replaces today's `CAP-PRIVATE: function 'helper' is private to lib/a.cap` for names; the
  CAP-PRIVATE code stays for the hint so existing tests and editor integrations keep their code.
- Suggestions (`did you mean`) draw only on names visible from the file.
- All messages show written names (section 3.1, display).

### 3.5 The language server (tools/lsp.cap)

The server publishes the compiler's diagnostics (`textDocument/publishDiagnostics`) and nothing
that depends on names (no hover, completion, definition or rename yet), and `tests/lsp/` compares
its output with the compiler's for every test program. It links the same checker, so it follows
automatically; the work is re-running `tests/lsp/sessions.py` and the fuzzers, and deciding that
future navigation features resolve through the same per-file tables (expose `resolve_names()`'s
tables from the checker rather than re-deriving them).

### 3.6 Stage 0 (bootstrap/capstan0.py)

Stage 0 compiles the compiler and runs every conformance program for the stage-0 agreement check.
It does not enforce visibility, and emits one Python function `fn_<name>` per function into one
namespace, so two files' private `helper`s would silently overwrite each other: the last
definition wins, which is exactly the bug the unique-names rule fixed in the real compiler. Stage
0 therefore needs the same resolution step, in miniature: number the files, rename private
top-level declarations and their references per file before emitting. It already tracks each
token's file and the import graph; the scope walk is about 150 lines of Python. The compiler's own
sources can avoid depending on it (keep the compiler's private names unique, enforced by a test)
so that a stage-0 mistake here cannot corrupt the bootstrap; then stage 0 needs the feature only
for conformance programs that use it.

### 3.7 Tests

- accept: two imported files and the entry file each declare private `helper`, `limit`, `Vault`,
  a private generic and a private interface of the same names; each file's code runs its own
  (output distinguishes them); a private struct and an exported function of another file with
  different names interoperate as before. Stage-0 agreement and both backends.
- reject/diagnostics: same file twice; two exports; private declaration against a visible export
  (both orders of import); private name of another file used without a local declaration
  (unknown, with the hint); method of another file's private struct by its made-up name; each
  message with file names when two same-named declarations are involved.
- soundness regressions from #1012 and this branch, restated: a call checked against one
  declaration can never run another (two generics of one name in two files; a generic and a plain
  function; instance names `helper$m3$int` against `helper$m5$int`); impl coherence across files
  with same-named private types (`impl Show for Vault` in two files must be two impls, keyed by
  internal names, not a duplicate); function-type names built from same-named private types
  (`fn(Vault) -> int` in two files are two types).
- generated names: `cn()` round-trip for `name$mN` forms, and the "generated names cannot be
  written" tests extended to the new form.
- mutation campaign entries for the resolver; fuzzing: the differential fuzzer generates
  multi-file programs with deliberately colliding private names.
- the std audit as a test: every `lib/std` module's export list equals its documented API.

## 4. What existing programs see

- Nothing that compiles today stops compiling, except a file that privately declares a name it
  also imports as an export; today that is already a "declared more than once" error, so there is
  no new rejection.
- Programs rejected today for a private/private or private/export collision across files compile.
- Generated C identifiers for private declarations change; behaviour does not.
- `CAP-PRIVATE: function 'x' is private to ...` becomes "unknown function 'x'" with the hint
  (code kept).

## 5. Risks

1. **A reference resolved differently by two passes.** This is the class of bug #1012 fixed. The
   design's answer is that only one pass resolves names and everything later sees unique names;
   the risk is then confined to that pass and to code that builds names from strings
   (`x + "__" + m`, `"$apply" + name`, `"dispatch$" + iface`, impl keys, `leading_word()`). Each
   such site must be reviewed; a debug check that every reference after resolution names an
   existing declaration (already true: unknown names are errors) catches omissions loudly rather
   than silently.
2. **The resolver's scope walk disagrees with the checker's scoping.** Today's visibility walk
   has the same exposure, and a mismatch there produces an error, not a miscompile. After this
   proposal a mismatch could bind a name to another file's declaration only if that declaration
   is exported (private ones are not in the file's table at all), which is no worse than today.
3. **Impl coherence and instance names.** Impl keys and instance names are built from mangled
   type names; with internal names they stay unique, but every `display` entry must be added or
   diagnostics will show `$m3`. A test greps all diagnostics of the test suite for `$m`.
4. **Stage 0 divergence** (section 3.6): mitigated by keeping the compiler's own private names
   unique and testing that.
5. **Proof and pinned artefacts.** Everything from the laundering-analysis marker in `checker.cap`
   is pinned byte for byte and keyed by names and binding ids; the design does not touch it
   (names are rewritten before it runs), and `native.cap`'s output is unchanged for a given
   program up to symbol-map text. Both must be confirmed by the pin script and `e2e_tv.py`.
6. **Readability of generated C** for debugging: `fn_0helper_Sm3`. Acceptable; the symbol map and
   a comment per function give the written name and file.
7. **A weaker guarantee by accident.** "Private means invisible" must not become "private means
   unchecked": the exposure rule and use-site checks stay, and the tests of this branch stay
   unchanged as the regression suite.

## 6. Estimate

For one agent working in the language lane, with reviews, as a stack of small pull requests:

| Step | Work | Size |
| --- | --- | --- |
| 1 | `resolve_names()`: per-file tables, internal names, reference rewriting; display entries; replaces `check_unique_names()` and the name half of `check_visibility()`; removes `name$local` | about 350 lines of `checker.cap`; 2 days |
| 2 | Audit of name-building sites and of Seachest's exemption; constants through `cn()` in `codegen.cap`; symbol map | 1 day |
| 3 | Diagnostics (section 3.4) and their tests | 1 day |
| 4 | Stage 0 resolution step; test that the compiler's private names are unique | 1 day |
| 5 | Accept, reject, diagnostics, generated-name, fuzz and mutation tests (section 3.7) | 2 days |
| 6 | `lib/std` export audit and its test; SPEC, V0.5-DESIGN section 6 amendment, changelog | 1 day |
| 7 | Full suite, native e2e, pins, LSP sessions; independent review and fixes | 2 days |

About ten working days, of which the resolver itself is two; the rest is making sure nothing still
finds a declaration by a name that is no longer unique. The first three steps can merge behind
the existing unique-names rule (internal names in place, collisions still refused), so the rule is
relaxed in one small, separately reviewed pull request at the end.

## 7. Open questions for David

1. Stable module identity (path hash) now, or file index until separate compilation exists?
2. Should a private declaration be allowed to hide an *export* it can see (section 2 says no)?
3. Keep `CAP-PRIVATE` as the code on the "unknown ... (private in lib/a.cap)" hint, or use a new
   code?
4. Is the `lib/std` export audit part of this work or of the T1 standard-library lane?
