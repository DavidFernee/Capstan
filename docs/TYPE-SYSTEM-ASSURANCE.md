# Type-system assurance and acceptance matrix

**Status:** contributor test plan; not a language specification or proof  
**Baseline inspected:** `main` at `bc0a283df5a964e7340cd48ec8ce4a1e8fb3acde` (2026-11-24)  
**Related design:** [v0.5 generics, interfaces and closures proposal](V0.5-DESIGN.md), PR #49  
**Purpose:** make the type-system claims testable, distinguish existing guarantees from proposed ones, and prevent generic implementation from weakening established security checks.

This document records a test strategy. A row marked **required** is an acceptance gate for the relevant feature, not a claim that the test or feature already exists. Passing tests provide evidence, not a mechanically checked proof of soundness.

## 1. Current baseline: what is implemented

The current front end uses a recursive `Type` value with a kind, optional name and recursively nested type arguments. `type_eq` is structural; `assignable` accepts exact equality and lifting a value into an optional of that exact type. The checker has no general type variables, substitution environment, user-defined generic declarations, interface constraints or trait solver.

Current built-in type constructors include `List<T>`, `Map<T>`, `Grant<P>` and `T?`. The language specification describes these built-ins; their presence is not evidence that user-defined generics exist.

| Existing invariant | Current enforcement point | Existing test evidence / coverage |
|---|---|---|
| Exact structural type equality; no subtyping or variance | `compiler/ast.cap: type_eq, assignable` | `tests/diagnostics/type_mismatch.cap`, `tests/diagnostics/compare_different_enums.cap` and type-specific diagnostics |
| Optional values are explicit; no nested optionals; no optional collection elements | `compiler/checker.cap: check_type` | `tests/diagnostics/nested_optional.cap`, `tests/diagnostics/void_optional.cap`, `tests/reject/optional_*.cap` |
| Tainted input cannot be assigned to trusted string without validation/escaping | `mismatch`, `expect_type`, sink checks | `tests/reject/tainted_as_trusted.cap`, `tests/reject/taint_char_trusted.cap`, `tests/reject/tainted_into_html.cap` |
| Secret is not printable or coercible to ordinary text | `mismatch` and secret-specific expression/sink checks | `tests/reject/secret_*.cap`, `tests/reject/hash_of_secret.cap` |
| Context-escaped text cannot be used as ordinary trusted string | `mismatch`, contextual sink checks | `tests/reject/tainted_into_html.cap` and HTML/log-specific conformance and rejection tests |
| Grants cannot be stored in ordinary fields, enums, collections or constants, and cannot be returned | `contains_grant`, `check_type`, `check_fn`, `check_program` | `tests/reject/grant_in_collection.cap`, `grant_stored.cap`, `grant_returned.cap` |
| Protected calls require a matching grant; policy arguments remain role-bound | `check_call`, `check_fn`, runtime re-check | grant diagnostics/rejection tests and `tests/unit/grant_reference.py` |
| Enum matches reject optional values and require exhaustive variants unless there is a final `else` | `check_match` | `tests/reject/match_not_exhaustive.cap`, `tests/reject/match_optional.cap`, match diagnostics |
| Unknown names and malformed type usage produce compiler diagnostics before code generation | parser and checker | `tests/diagnostics/`, `tests/recovery/` |
| Imported source files are loaded into one declaration set; imports are path-restricted | `compiler/main.cap` | import/path tests; this is not yet the proposed public/private module model |

### Baseline caveats

- The current type representation is structurally recursive but does not define a general recursive-type or generic-instantiation algorithm.
- `contains_grant(Type)` recursively examines explicit type arguments. Named structs are separately validated field-by-field today. Once generic wrappers exist, the checker must inspect the fully substituted concrete structure; it must not assume that checking only the outer type name is sufficient.
- The current import loader flattens declarations into a shared compilation input. It is not yet a separate compilation/link model with exported interfaces or independently compiled module metadata.
- The existing suite has broad negative coverage, but that does not establish that every path through a future substitution engine is covered.

## 2. Generic implementation acceptance matrix

The following gates apply to the implementation stages in PR #49. Each security-sensitive rejection needs at least one negative test. Each positive test should prove that the feature remains usable and that the test is not merely rejected for an unrelated reason.

| Area | Required positive tests | Required negative/adversarial tests | Acceptance condition |
|---|---|---|---|
| Type parameters and parsing | Explicit type arguments; nested arguments such as `Map<List<T>>`; adjacent `>>` shift tokens remain unambiguous | Unknown parameter, duplicate parameter, wrong arity, malformed nested arguments, type parameter out of scope | Parser and resolver produce one unambiguous resolved type tree |
| Substitution | Substitute a parameter at every nested occurrence in fields, arguments, returns and enum payloads | Missing substitution, extra argument, wrong kind/arity, unresolved variable | Substitution is total for a well-formed instantiation and never leaves a free type variable |
| Invariance and assignability | Exact `Box<int>` to `Box<int>`; explicit optional lift where specified | `Box<int>` to `Box<string>`; `Box<Tainted>` to `Box<string>`; accidental covariance/contravariance | Only exact substituted arguments are assignable; existing optional rule remains unchanged |
| Security qualifier preservation | Generic identity/wrapper preserves `Tainted`, `Secret`, `Html` and `LogText` exactly | Attempt to pass substituted `Tainted` to trusted sink; print/interpolate/hash a substituted `Secret`; use `Html`/ `LogText` in wrong context | Substitution, inference, method lookup and monomorphisation preserve all security-relevant type kinds |
| Grant containment | Generic values with no grants instantiate normally | `Box<Grant<P>>`, nested `List<Box<Grant<P>>>`, generic enum payload, optional/wrapper nesting, return/storage/constant/capture through a type parameter | Every storage, return and capture prohibition is applied after substitution and recursively |
| Generic function inference | One uniquely inferred solution; explicit type arguments; nested argument constraints | Unused type parameter, ambiguous solution, inconsistent arguments, inference that would widen `Tainted` or `Secret` | Inference succeeds only when there is exactly one solution under invariant equality |
| Constraint checking | A declared interface implementation satisfies every required signature | Missing method, wrong parameter/return type, visibility mismatch, method with same name but no declared impl | Generic bodies can use only operations justified by declared constraints |
| Coherence | One implementation; repeated use of same resolved implementation | Duplicate impl in one file, duplicate across imports, overlapping concrete or parameterised impl heads, unconstrained impl parameters, reverse import order | At most one applicable implementation exists across the complete compilation/link unit; source order cannot select a winner |
| Module visibility | Public generic declaration over public types; private helper used inside its defining module | Access private declaration through alias, nested type, generic bound, interface, enum variant or re-export; public signature exposes private type | Visibility is checked at every reference and over all public signature components |
| Recursive data types | Stable recursive shape such as `Node<T> { List<Node<T>> children; }`; ordinary recursive function | Infinite type expansion; unguarded or malformed recursion if disallowed by representation | Stable recursion is accepted; expanding instantiation is rejected with a bounded diagnostic |
| Instantiation termination | Finite mutually recursive templates with stable arguments | `F<T> -> F<List<T>>`; mutually expanding `A<T> -> B<List<T>> -> A<List<List<T>>>` | Cycle detection distinguishes same-instantiation recursion from strictly expanding arguments |
| Resource bounds | Near-limit valid instantiation set; deterministic repeated builds | Many templates each below per-template cap but above global cap; deeply nested substituted types; aggregate node/work explosion | Hard global budgets cover count, depth, substituted-type size and total work; over-budget builds fail before code generation |
| Generic enum matching | Exhaustive match over concrete generic enum payloads; payload bindings have substituted types | Missing/duplicate/unknown variant; wrong payload arity; optional scrutinee; payload type confusion | Exhaustiveness and payload binding checks operate on the concrete instantiated enum |
| Diagnostics | Stable, source-located errors include template and concrete arguments | Same invalid program under reversed import/declaration order; multiple independent invalid instantiations | Diagnostic category and meaning are stable; no partial C is emitted |
| Bootstrap and backends | Stage-0 and self-hosted compiler agree; generated C builds under GCC and Clang | Divergence under bootstrap, `-O0`, `-O2`, `-O3`, sanitizers or strict C warnings | Same acceptance/rejection and program behaviour across supported compiler paths |

## 3. Interface coherence and module identity

PR #49 currently says a type/interface pair has at most one implementation in a compilation unit. That statement needs a precise boundary before implementation.

Recommended initial rule:

**Compilation-unit boundary:** for the current source-import model, one compilation unit is the root source plus the transitive closure of its imports after canonical source deduplication. Every implementation in that closure participates in one coherence check, even when the defining source is not directly imported by the root. Separate compiler invocations are separate units unless a future package/link model explicitly combines them; that future boundary must repeat the uniqueness check before executable output is produced.

1. An `impl Interface for Type` must be declared in the module defining either `Interface` or `Type` (an orphan restriction).
2. The compiler collects implementation identities across all transitively imported modules before resolving constrained generic calls.
3. Two implementations for the same resolved pair are an error, including when they originate in separate files or are imported through different paths.
4. Import order, declaration order and file traversal order cannot affect the selected implementation.
5. There is no blanket or overlapping implementation in the initial language subset.
6. A public implementation cannot expose a private interface or implementing type through a public signature.

Required fixtures should include a three-module diamond import, two modules independently implementing the same pair, and an import-order permutation. If Capstan later supports separately compiled modules, the same uniqueness rule must be enforced at the link/package boundary; per-file checks alone are insufficient.

The orphan rule must be evaluated using resolved `DeclId` ownership, not matching short names. Two modules that each declare a type named `Widget` define different nominal types; an implementation of an interface for one must not satisfy a constraint on the other. Conversely, duplicate implementations for the same resolved pair must be rejected even if the source files are reached through different import paths that canonicalize to the same module.

## 4. Recursive types versus expanding instantiation

These are different problems and must have different compiler rules.

- **Stable recursive type:** `Node<T>` contains `List<Node<T>>`. The type constructor and its argument are unchanged by the recursive edge. This is ordinary recursive data and should be accepted if the runtime representation supports it.
- **Expanding instantiation:** while checking `F<T>`, the compiler requests `F<List<T>>`, then `F<List<List<T>>>`. The argument grows at each step. This must stop under a deterministic instantiation budget, preferably with an early expansion-cycle diagnostic.
- **Mutual expansion:** `A<T>` requests `B<List<T>>`, which requests `A<List<List<T>>>`. Detection must span the instantiation stack, not just direct self-calls.
- **Ordinary recursive function:** `f<T>` calls `f<T>`. This is runtime recursion, not new type instantiation, and must not be rejected as an expanding type cycle.

Tests must assert both acceptance of stable recursion and rejection of expansion. A single generic “cycle detected” flag is not an adequate algorithm.

## 5. Resource accounting

The proposed per-template limit (256) and depth limit (32) are useful local guards but do not bound total compilation work. Before enabling arbitrary instantiation, the compiler should maintain deterministic, compilation-wide counters:

- number of distinct concrete instantiations;
- maximum active instantiation depth;
- aggregate nodes (or a conservative byte estimate) in substituted types and generated checked representations;
- a deterministic work counter for substitution, constraint resolution and type checking.

Each counter needs a hard ceiling that cannot be disabled by a user flag. If configurable limits are later exposed, configuration may lower a ceiling but must not raise it above the compiler's hard safety maximum. The failure must be an ordinary diagnostic, emitted before code generation, not a stack overflow, allocator failure or process abort.

Stress tests should generate inputs immediately below, at and above each limit. Also test many individually small templates to ensure the global budget, rather than only per-template budgets, is effective. Repeat the same source with declaration and import order permuted and require the same limit decision.

## 6. Security preservation rules

The generic checker must preserve these invariants at every boundary:

- **Taint:** a type variable inferred from `Tainted` remains `Tainted` in every substituted occurrence. No generic helper, interface method, collection operation or wrapper may make it assignable to trusted `string`.
- **Secrets:** `Secret` remains non-printable and non-interpolable after substitution. Generic formatting, equality, hashing and interface dispatch must not create an alternate route to reveal it.
- **Contextual escaping:** `Html` and `LogText` remain context-specific. Substitution cannot erase the output context or make an escaped value a general trusted string.
- **Grants/capabilities:** grant-containing types remain non-storable, non-returnable and non-capturable, including through nested generic types and aliases. Protected-call checks must survive static interface dispatch.
- **Type-level invariants:** concrete instantiation must re-check struct/enum field constraints and method contracts. A template's unchecked body is never sufficient evidence for a concrete instantiation.
- **No codegen before checking:** no unresolved type variable, failed constraint, ambiguous impl or over-budget instantiation reaches C generation.

These are semantic requirements. They are not satisfied merely because the generated C compiles or because a positive example runs.

## 7. Closures and secret lifetime (dependent feature)

Closure acceptance depends on generic and type metadata, but closure-specific runtime checks are separate:

- Capture set equals the free-variable set: no omitted or accidental capture.
- Captured scalar binding is a snapshot; copying a reference copies the pointer, not the object. Mutation through another alias remains observable.
- A captured heap object remains reachable after the creating frame returns, including nested closures and objects reachable through containers.
- A grant cannot be captured directly or through a generic wrapper.
- If secret capture is allowed, test every copy and every environment reclamation path. A tracing collector's eventual collection is not a prompt-erasure guarantee; documentation must not claim deterministic erasure unless the runtime provides it.
- Closure environments must be included in heap/resource accounting.

## 8. Test execution and release evidence

For each implementation PR:

1. Add focused parser, checker, rejection and positive conformance fixtures with the feature.
2. Run the smallest relevant test sections locally and record exact commands and results.
3. Run the full standard suite: `tests/run.sh`.
4. Run `tests/run.sh --full` before declaring the feature release-ready; this includes coverage, mutation and benchmark gates.
5. Verify bootstrap fixpoint and compiler self-check (`--strict`).
6. Verify generated C with GCC and Clang, and behaviour at `-O0`, `-O2` and `-O3`.
7. Run sanitizers and fuzz/mutation tests on parser, substitution and constraint paths.
8. Confirm no partially checked generic reaches code generation.
9. Record any unsupported proof claim explicitly. Tests, fuzzing and review are not formal verification.

Suggested feature test directories are `tests/generics/parser/`, `tests/generics/positive/`, `tests/generics/reject/`, `tests/generics/limits/`, `tests/generics/modules/` and `tests/generics/security/`. These are proposed locations, not existing directories.

## 9. Implementation gates and dependencies

| Gate | Dependency | Must pass before |
|---|---|---|
| G0 — baseline inventory | Existing compiler and tests | Any v0.5 implementation |
| G0.5 — module graph, canonical source identity, deterministic lookup and declaration IDs | G0 | Generic nominal identity, substitution keys and interface coherence |
| G1 — parameter identity and structural substitution | G0, G0.5 | Generic structs/enums/functions |
| G2 — substituted type validation and qualifier preservation | G1 | Any generic value reaches ordinary checking |
| G3 — monomorphisation and global resource budgets | G1, G2 | Generic code generation |
| G4 — constraints and cross-module coherence | G0.5, G1–G3; explicit impl ownership rule | Interface-constrained generic calls |
| G5 — generic exhaustiveness and payload typing | G1–G3 | Generic enum use in production code |
| G6 — Result and propagation | G1–G5 | Error propagation syntax |
| G7 — closures, capture and GC/secret rules | G0.5, G1–G4; runtime support | Closure expressions and Shroud typed messages |
| G8 — bootstrap, differential, fuzz and release evidence | G0–G7 | v0.5/v0.6 release claim |

The sequence is intentionally conservative. No later feature should force a weakening of an earlier security invariant to make its API convenient.

**Ordering clarification:** G0.5 is a semantic prerequisite, not a demand that the entire visibility migration be completed before generics. It establishes the identity and lookup substrate only. Public/private enforcement and recursive API-surface closure may be implemented as a later gate, but no generic nominal type, substitution cache or interface-coherence decision may use an unqualified source name as declaration identity.


## 10. Type identity and substitution contract

The current implementation makes Type a recursive value containing a kind, a string name and nested arguments. type_eq compares those fields structurally. This is sufficient for the current closed set of types, but it is not a safe identity model for generic parameters or imported declarations.

The following contract is recommended for the first generic implementation. It is an implementation constraint, not a commitment to a particular in-memory layout.

### 10.1 Parameter identity

A type parameter must have a stable identity independent of its spelling. Use a declaration identity plus a parameter ordinal (or an equivalent unforgeable compiler-local ID). The source name is retained for diagnostics only.

For example, the two parameters named T in left<T> and right<T> are distinct. Likewise, a nested declaration or imported declaration must not capture a parameter merely because its name matches. Reject duplicate parameter names within one binder, but do not use names as substitution keys.

The type representation therefore needs an explicit type-variable form whose identity is not overloaded onto the nominal type-name field. Nominal struct, enum and interface identity should likewise resolve to a declaration/module identity before equality or coherence checks; bare source spelling is not a robust cross-module key.

### 10.2 Substitution operation

Define substitution as a pure structural operation: substitute(type, environment) -> Result<Type, Diagnostic>, where the environment maps parameter identities to fully resolved concrete types.

Required behaviour:

1. A type variable is replaced only by the exact matching parameter identity.
2. A nominal type retains its resolved declaration identity and recursively substitutes each argument.
3. Built-in constructors (List, Map, optional and Grant<P>) retain their constructor and recursively substitute their arguments/policy identity.
4. Security-relevant atomic types (Tainted, Secret, Html, LogText) are never normalised to ordinary string; they remain distinct leaves.
5. A missing binding is an unresolved-variable error. An unused environment entry is not silently applied to another binder.
6. The result is validated after substitution, including arity, kind, optional restrictions, field/variant restrictions and recursive grant containment.
7. Substitution does not mutate the template AST or a shared type node. A failed substitution cannot leave a partially rewritten template for a later instantiation.
8. The operation is bounded by the same compilation-wide type-node/work budget used by instantiation; recursive traversal must not consume unbounded stack.

The substitution environment must be complete for every generic declaration being instantiated. Do not treat an unresolved variable as a wildcard or as an error type that remains assignable.

### 10.3 Equality, assignability and canonical instantiation keys

Keep three concepts separate:

- Type identity/equality: resolved nominal identity plus recursively equal arguments; type variables compare by binder identity and ordinal.
- Assignability: the language's explicit rules applied to already resolved types. Invariance means generic arguments must be equal; substitution must not introduce a variance shortcut.
- Instantiation identity: the generic declaration identity plus its ordered, canonical concrete argument vector. This key drives memoisation and cycle detection; it must not depend on source formatting or import order.

Do not use rendered type_str output as an equality or cache key. It is a diagnostic representation and can be ambiguous when declarations share names across modules.

### 10.4 Instantiation stack and growth detection

Maintain an active stack of canonical instantiation keys. Re-entering the same key is stable recursion and should reuse the in-progress checked representation where the recursive type model permits it. A new key with structurally growing arguments is a distinct instantiation and must consume the global budget.

The checker must not reject ordinary recursive calls to the same concrete function or stable recursive data such as Node<T> { List<Node<T>> children; }. Conversely, F<T> -> F<List<T>> and mutually expanding equivalents must not evade limits by alternating templates.

An early growth diagnostic is useful, but the hard global budget remains the safety backstop. Growth detection is not a substitute for bounded accounting.

### 10.5 Required focused tests

- Same parameter spelling in two generic declarations does not cross-substitute.
- Nested binders and imported declarations cannot capture one another's parameters.
- Every occurrence of a parameter is substituted in fields, enum payloads, function parameters, returns and nested arguments.
- Missing and extra bindings fail deterministically without mutating the template.
- Substitution preserves Tainted, Secret, Html, LogText and nested Grant<P> exactly.
- Nominal types with the same short name in different modules do not compare equal or collide in the instantiation cache.
- Equivalent instantiations reached through different import/declaration orders share one canonical cache entry.
- Stable recursion is accepted; direct and mutual expanding instantiation hit a deterministic diagnostic/budget.
- A deliberately deep type tree fails within the node/work budget rather than exhausting the host stack.

These tests should precede generic code generation. Until the type-variable identity, nominal identity and substitution contracts are settled, adding parser syntax alone would create an unstable foundation for constraints, coherence, diagnostics and monomorphisation.


## 11. Module identity and name resolution are prerequisites, not just visibility checks

The current compiler does not yet have the module model described by the v0.5 proposal. The import loader in compiler/main.cap flattens declarations from every loaded file into one List<Node>. Node.file preserves the source-file index, but compiler/checker.cap registers top-level declarations in global maps keyed by the unqualified source name (for example structs, enums, functions, policies and constants). Type normalisation and lookup then resolve by that name. The loader records import origin only for read-error reporting; it does not retain a durable importer-to-imported-module graph for semantic access checks.

Consequently, adding a public/private flag and checking Node.file at a few reference sites would not be enough. Before module visibility can be implemented safely, the design must define:

1. **Module identity:** a stable identity for each loaded source module, distinct from its path spelling. Define whether identity is canonicalised filesystem identity, a compiler-assigned module ID within one build, or a package/module name. State the treatment of symlinks and the same file reached through multiple import paths.
2. **Import graph:** retain directed import edges, including the importing module and import declaration location. Define whether visibility is direct-import-only or transitive, and whether re-export exists. The current breadth-first loader does not preserve these semantics as a graph.
3. **Name resolution:** define how an unqualified identifier resolves when two imported modules export the same name. Define qualified names/aliases or an explicit ambiguity error. Resolution must not depend on traversal order or whichever declaration overwrites a Map entry.
4. **Declaration identity:** resolve each nominal type, function, interface, policy and constant reference to a declaration identity before type equality, substitution, overload/impl lookup or code generation. A short name is not a stable key.
5. **Member/associated visibility:** specify how method declarations lifted out of struct bodies retain their owning module/type and visibility, and how enum variants and interface implementations participate in access checks.
6. **Public signature closure:** check every type reachable from an exported declaration, including generic parameters/bounds, nested generic arguments, fields, enum payloads, function parameters/returns, interface methods and impl methods. Aliases/re-exports must not create an alternate path to a private declaration.

Required tests: two imported modules exporting the same type/function name; one private and one public declaration with the same short name; direct versus transitive imports; import-order permutations; the same source reached through two paths; symlink/path alias policy where supported; public signatures that leak private types through nested generic arguments or constraints; and method/variant access across module boundaries. All should produce deterministic resolution independent of import queue order.

This is a design dependency for generic substitution and coherence as well as visibility: canonical type and implementation identities cannot be made reliable while nominal resolution remains name-only. It should be resolved before a module-visibility implementation or generic cache is built on top of the current global maps.


## 12. Minimum module-resolution contract for v0.5

The current loader resolves `import "lib/util.cap";` relative to the importing file, deduplicates using the resolved path string, queues imports breadth-first, and then flattens declarations into one list. `Node.file` preserves source provenance, but the checker registers declarations in global maps keyed by unqualified names. The importer's semantic graph is not retained. This is insufficient to implement the proposal's statement that each source file is a module.

The following is a conservative minimum contract, not a requirement for a package manager or separately compiled modules:

1. **Compilation-local module identity.** Assign each loaded source unit a stable internal `ModuleId`. Keep its display/source path separately. Define canonical file identity and the compilation-root boundary. Path normalization must not silently allow a physical source to be loaded twice through aliases. Specify symlink handling; where canonical identity cannot be established reliably, reject ambiguous aliases rather than treating one physical source as distinct modules.
2. **Retained import graph.** Preserve importer-to-imported-module edges, including source location and written import path. Recommended v0.5 rule: a module may refer to its own declarations and public declarations of modules it directly imports. Transitive imports are not implicitly in scope. Re-exports are out of scope and must not happen accidentally through the flattened declaration list.
3. **Deterministic lookup.** Give imports explicit aliases and require qualified cross-module references, or define a unique unqualified lookup set and reject collisions with a diagnostic listing all candidates. Resolution must not depend on breadth-first traversal, declaration order or map insertion order.
4. **Declaration identity.** Assign every nominal type, interface, policy, function and constant a stable `DeclId` associated with its `ModuleId`. Type equality, generic substitution and instantiation keys, interface coherence and generated symbol identity use declaration identity; source spelling is for diagnostics only.
5. **Recursive visibility closure.** A public declaration must not expose private declarations through parameter or return types, nested generic arguments, constraints/bounds, fields, enum variants, methods or impl-associated declarations. Specify whether member visibility inherits from its parent or is independently declared.
6. **Path/graph adversarial tests.** Cover same-named declarations in sibling imports, direct versus transitive access, aliases, ambiguity independent of import order, repeated imports, normalized path aliases, symlink aliases where supported, and private-type leaks through generic bounds, fields, variants and methods.

**Dependency gate:** module and declaration identity must be settled before generic nominal types and interface coherence are accepted as complete. If implementation is staged later, generic implementation must remain blocked from relying on unqualified global-name identity in the interim. These tests are distinct from ordinary visibility-flag tests: they establish which declaration a reference denotes before asking whether that declaration is accessible.


## 13. Generic implementation declarations must be in scope or explicitly excluded

The v0.5 proposal introduces generic structs, enums and functions, and generic interfaces, but its only `impl` example is concrete:

```capstan
impl Comparable<int> for int {
    bool less(int self, int other) { return self < other; }
}
```

It does not specify whether an implementation may bind its own type parameters, for example `impl<T> Comparable<T> for Box<T>`, or how such parameters are constrained and included in coherence. This is a material language-scope decision, not merely syntax polish.

There are two coherent choices:

1. **Support generic impls in v0.5.** Define binder identity and constraints on impl parameters, orphan ownership, and overlap checking over parameterised impl heads after substitution. Required cases include duplicate generic impls, overlapping heads such as `impl<T> I for Box<T>` versus `impl I for Box<int>`, unconstrained parameters, and coherence across the complete import closure.
2. **Exclude generic impls in v0.5.** State that impl heads must be fully concrete, reject free type parameters in impl heads, and document the limitation: generic types cannot provide one interface implementation uniformly for all type arguments. Do not silently approximate a generic impl as a finite set of observed instantiations.

Whichever choice is made, coherence must use resolved interface/type declaration identities and be independent of source and import order. If generic impls are deferred, the design must avoid syntax or inference that accidentally accepts them.

The acceptance matrix must not assume generic impls exist until the proposal explicitly selects the first option. The compiler must not accidentally accept an unconstrained or overlapping implementation merely because a concrete test instantiation happens to be unique.


## 14. Generic inference and interface dispatch must preserve security effects

The v0.5 proposal says that generic arguments are inferred from value arguments when there is exactly one valid solution, and that interface calls are resolved to direct calls after monomorphisation. Those are reasonable implementation choices, but the design does not yet define the inference relation or how protected-call requirements survive interface abstraction.

### 14.1 Inference must be structural and qualifier-preserving

Inference should be a bounded structural unification operation over the declared parameter types and actual argument types. It must not be a permissive conversion search. In particular:

- A type variable is identified by its declaration binder and ordinal, never by its spelling.
- Matching a type constructor requires the same constructor and arity; nominal types require the same resolved declaration identity.
- Repeated occurrences of one type variable must infer exactly the same type. Conflicting candidates are an error, not a widening opportunity.
- Security-relevant leaves remain exact: `Tainted`, `Secret`, `Html`, `LogText` and `Grant<P>` cannot be erased, converted to a weaker qualifier or inferred as an unrelated nominal type.
- Inference uses only the value-argument positions specified by the proposal. It must not silently use expected return type, ambient context, declaration order or runtime values to choose a candidate.
- Every declared type parameter must have one complete solution. Unused or underconstrained parameters require explicit type arguments or a diagnostic.
- The inferred substitution is immutable and is then passed through the same bounded substitution, type validation, constraint checking and grant-containment checks as explicit type arguments.

Required tests include repeated-variable conflict; nested `List<T>` and optional matching; same-short-name nominal types from different modules; explicit versus inferred argument equivalence; `Tainted` and `Secret` preservation through nested arguments; `Grant<P>` versus `Grant<Q>`; and an ambiguous or unused type variable. Permuting argument/declaration/import order must not change the result.

### 14.2 Protected-call requirements are part of an interface method contract

In the current checker, a direct protected call is not accepted merely because its arguments otherwise match. `check_call` resolves the concrete function declaration, reads its `protected(P)` annotation, and requires a first argument of exactly `Grant<P>`. The protected function body is separately checked with a privileged context. This is an explicit security boundary.

The v0.5 interface proposal describes method signatures and static dispatch, but does not specify how a protected implementation's policy requirement is represented in the interface contract. A generic caller checked only against an ordinary-looking interface signature must not be able to dispatch to a protected implementation, nor may an implementation silently introduce or weaken a protection requirement.

The design must choose and specify a rule. The minimum safe contract is:

1. A protected interface method declares its policy identity and grant parameter position as part of its callable signature/effect.
2. A generic call must provide exactly the corresponding `Grant<P>`; a grant for another policy is not substitutable.
3. An implementation must match the interface's protection contract exactly. It cannot weaken a protected requirement, substitute another policy, or add an undeclared protected requirement.
4. After substitution and implementation selection, the concrete target is checked against the interface contract before code generation.
5. The implementation body is checked under the same privileged-context rules as an ordinary protected function. Calling through an interface does not itself confer privilege.

Required negative tests: call without a grant; wrong-policy grant; implementation effect mismatch in either direction; generic substitution changing the policy identity; and an interface call whose selected implementation cannot be proven unique. Positive tests must show that the correct grant permits the protected operation without granting ambient privilege to the generic caller.

### 14.3 Grant non-escape must be one recursive rule

The current checker already uses recursive `contains_grant` for function returns, struct fields, enum payloads and constants. The generic implementation must preserve that property through arbitrarily nested type constructors and type-variable substitution. Do not duplicate shallow checks such as testing only whether the immediate collection element is `TY_GRANT`.

Define a single recursive, bounded predicate over the fully substituted type and apply it consistently to every position that can extend a grant's lifetime or hide it from a caller: aggregate storage, return values, closure environments/captures, constants, and any future generic container or interface-associated value. Keep the intentional request-scoped local/parameter use distinct from heap storage and escape. Test nested wrappers (including optional and multiple aggregate layers), aliases, substituted type variables, and closure capture. The rule must be evaluated after substitution as well as on declaration templates.

These requirements close a gap between the existing concrete protected-call model and the proposed generic/static-dispatch model. They do not require runtime dispatch or a general-purpose effect system; they require the existing policy/grant semantics to remain explicit and invariant under abstraction.


## 15. Generic templates require abstract checking; Result propagation needs a defined expression form

### 15.1 Check generic declarations independently of observed instantiations

The proposal states that generic bodies may use only operations supplied by declared constraints, and that each concrete instantiation is type-checked after substitution. It does not define the abstract checking phase that enforces the first rule before concrete call sites are considered.

Require two distinct phases:

1. **Template validation.** Check each generic declaration once in an abstract environment containing its binder-identified type variables and declared interface constraints. Every operation on a type variable must be justified by a declared bound or a language-defined operation valid for every type. Calls to other generic declarations must discharge their constraints symbolically from the caller's declared bounds. Missing or ambiguous obligations are errors at the template declaration, even if it is never instantiated. Check control flow, return completeness, protected-call/grant rules and all safety rules that do not depend on concrete layout or implementation selection.
2. **Concrete instance validation.** After substitution, resolve concrete interface implementations and recheck every property dependent on concrete types, declaration identity, layout or selected implementation. Recheck the security invariants that depend on the substituted type, including recursive grant containment and qualifier preservation. Only then may code generation consume the instance.

Neither phase emits C. A generic template must never be emitted as partially checked C. Acceptance of a template must not depend on which instantiation call sites happen to be present in the compilation unit.

Required tests:
- An invalid generic body is rejected even when the generic declaration is never instantiated.
- An operation supported by one concrete type but not justified by the generic bounds is rejected at the template.
- A generic function calling another generic function without proving its bound is rejected.
- Adding/removing unrelated instantiation sites does not change template acceptance.
- A valid abstract template whose concrete implementation is missing or ambiguous fails at concrete instance validation before code generation.
- No generated C is produced after either phase reports an error.

### 15.2 Result propagation is typed control flow, not merely a postfix operator

The proposal defines the value-level behaviour of postfix `?`, but the current expression parser's postfix loop handles member access and indexing only; it does not currently parse postfix expression operators. The existing postfix `?` in the parser is used for optional *types*. The Result operator therefore needs an explicit expression grammar and AST/control-flow representation, distinct from optional-type syntax.

Specify and test:
- Exact precedence and associativity when `?` follows a call, index, field access, parenthesised expression, or another postfix expression.
- The operand must be exactly `Result<U, E>`; the enclosing function must return `Result<V, E>` with exactly the same resolved error type. No optional lifting, error conversion, or implicit coercion.
- The success edge yields the `Ok` payload with its substituted type; the error edge constructs/returns the corresponding `Err` payload.
- The propagation edge is explicit in typed control flow and participates in definite-return/reachability analysis. It must not be modelled as an exception, hidden unwind or ordinary expression fallthrough.
- Evaluation order is left-to-right and the operand is evaluated exactly once, including when it is a call with side effects.
- Local values and temporary resources are handled consistently on both success and propagation edges. If destructors/finalizers or explicit cleanup are added, define their edge semantics before enabling `?` with them; do not silently introduce unwind behaviour.
- Nested propagation preserves the exact error type and does not change protected-call privilege or allow a grant to escape.

Required tests cover every operand form above, nested `?`, exact error-type mismatch, use outside a Result-returning function, side-effecting operand evaluated once, both CFG edges, return analysis, and cleanup/resource behaviour. Parser tests must distinguish `T?` in a type from `expr?` in an expression, including adjacent tokens in nested generic types and expressions.


## 16. Closure environments must preserve GC tracing and secret erasure independently

The closure proposal currently says that a closure environment containing captured bindings must be allocated and reclaimed through a "secret-aware runtime path" when it captures `Secret`. That wording is not compatible with the current collector's allocation model and should be corrected before implementation.

### 16.1 The environment and secret payload have different GC requirements

The current collector has three allocation kinds:
- kind 0: pointer-containing allocations, traced by the collector;
- kind 1: pointer-free atomic allocations;
- kind 2: pointer-free secret allocations, zeroed when reclaimed.

The runtime's `secret_env` creates a `Secret` as a `CapStr*` allocated with kind 2. A closure environment contains captured pointers and must therefore be pointer-scanned. Allocating the whole environment as kind 2 would suppress tracing of those captured pointers and could allow the referenced objects to be reclaimed while the closure still contains dangling references.

For the current opaque-pointer representation, the minimum safe model is:
1. Allocate the closure environment as an ordinary pointer-scanned GC object (kind 0).
2. Capture a `Secret` binding by copying its opaque pointer, not by copying its bytes into an ordinary allocation.
3. The environment's traced pointer keeps the original kind-2 secret payload reachable while the closure is reachable.
4. Once the secret allocation is unreachable, the existing collector wipes its bytes during sweep before reuse/free.
5. Captured ordinary references are traced by the same environment. Grant capture remains forbidden recursively through every nested type and capture path.

Do not mark a pointer-containing environment as atomic/secret merely to obtain wiping. If a future closure representation embeds secret bytes inline in an environment, it will need a separately specified representation that simultaneously supports pointer tracing and secret wiping; the current three allocation kinds do not provide that combination.

### 16.2 Erasure is collection-time, not lexical or deterministic

The collector conservatively scans stack and register roots. A stale pointer-shaped value can therefore keep an otherwise unreachable closure environment, and the secret it references, alive beyond the source-level scope or last apparent use. The language must describe this as wipe-on-collection, not immediate erasure at closure drop, lexical scope exit, or loss of the last source-level reference.

The guarantee is limited to the managed secret allocation. It does not establish that every transient copy in registers, stack slots, compiler temporaries, foreign libraries or OS/environment storage is synchronously erased. APIs and documentation must not overstate this guarantee.

### 16.3 Required runtime tests

- A closure retains a captured Secret across repeated forced collections; the secret remains readable only through permitted secret operations.
- Once the closure and all other references are genuinely unreachable, a subsequent collection wipes the secret allocation before reuse/free.
- Test both small-object page allocations and large-object allocations; the collector has separate sweep paths for each.
- A closure retaining ordinary reference-type captures keeps their objects alive and usable after the creating frame returns.
- Capturing a Grant directly or nested in optional/aggregate/generic wrappers is rejected.
- Test GC stress mode, GCC and Clang, and `-O0`, `-O2`, `-O3`; conservative register/stack roots can make collection timing optimisation-sensitive.
- Include a test-only observation mechanism for verifying wipe-before-reuse without exposing raw secret bytes or a production introspection API.

These are separate properties: environment reachability must be correct, grant non-escape must be enforced statically, and secret payload erasure must be verified at the collector boundary.


## 17. Closure capture analysis, aliasing and transitive capability non-escape

The closure contract needs an explicit capture-analysis algorithm. “All free-variable bindings” is not sufficient as an implementation requirement unless nested closures, aggregate values and capability-bearing types are covered.

### 17.1 Capture set is lexical, complete and deterministic

For each closure expression, compute the free-variable set relative to that closure's parameters and locally declared bindings. Capture every referenced outer binding exactly once, in deterministic declaration order (with a specified tie-breaker for nested scopes). Do not capture unrelated locals.

Nested closure conversion must be recursive:
- If an inner closure refers to a binding local to the enclosing closure, the inner closure captures that enclosing binding when it is created.
- If the enclosing closure needs an outer binding only to create or initialise the inner closure, the enclosing closure must itself capture that binding.
- A closure returned from a function must carry every binding required by its nested closures; no environment pointer may refer to the creator's stack frame.
- The compiler must not treat a name as local merely because it appears in an intermediate closure-conversion environment. Preserve the original lexical binding identity through every conversion step.

Capture identity is a binding identity, not just a variable spelling. Shadowed variables in nested scopes must never be conflated. Capture layout and generated environment fields must be deterministic across bootstrap and compiler versions.

### 17.2 By-value means snapshot of the binding, not deep immutability

Specify the following semantics:
- Scalars and immutable value-like values are copied at closure creation. Later reassignment of the original local binding does not change the captured value.
- For reference types, the pointer is copied. The referenced object is shared, not cloned; mutations through any alias are observable through the closure.
- Reassigning the original local reference variable after closure creation does not retarget the closure's captured pointer.
- A closure environment's binding slots are not implicitly mutable cells. There is no hidden reference capture or shared stack cell.
- Mutation of a captured heap object remains possible only through the language's ordinary checked mutability rules. The closure does not grant extra mutation authority.
- Function/closure values are immutable code-plus-environment pairs unless a separately specified operation replaces the entire function value. Calling a closure repeatedly observes mutations to shared captured objects, but not later reassignment of the source binding.

These rules distinguish snapshot semantics from deep-copy semantics and avoid accidental capture-by-reference of local variables.

### 17.3 Grant rejection is a recursive property of the resolved capture type

At closure creation, reject a capture if its fully resolved type contains `Grant<P>` anywhere. The predicate must recurse through:
- optional and collection constructors;
- every field of a nominal struct;
- every payload field of every nominal enum variant;
- generic type arguments after complete substitution;
- nested closure/function environment types, if function values can themselves contain captures.

The check must operate on canonical declaration identity, not a short type name, and must be bounded by the compiler's global type traversal/work budget. An unresolved type variable is not evidence that a capture is safe: the template must carry a proof/constraint that excludes Grant, or the capture must be rejected until concrete substitution proves the property.

The same grant-containment predicate must govern all escape boundaries: closure capture, function return, aggregate storage, constants, collection insertion, and any future heap allocation or asynchronous/task capture. Do not implement a weaker closure-specific check.

A grant obtained in a protected function may be used locally for the protected operation, but cannot be retained by a returned closure, nested closure, aggregate, collection or generic wrapper. A closure that does not reference the grant need not capture it.

### 17.4 Secret reachability follows the full captured object graph

A closure may capture a Secret directly or through an aggregate only under the section 16 allocation rule. The closure environment is pointer-scanned; all intermediate aggregates/containers must also be correctly traced; the original kind-2 secret payload remains reachable through that graph. Do not copy secret bytes into ordinary closure storage. Reclamation and wiping remain collection-time guarantees, not deterministic destruction.

The current runtime provides a useful starting point for container tracing: `CapList` and `CapMap` headers are allocated with `cap_alloc`; list `items`, map `keys` and map `vals` backing arrays are also allocated with `cap_alloc`, so pointer-bearing entries are scanned. The map's integer index table is allocated atomically because it contains indices, not pointers. This representation should be preserved or equivalently proven in any generic/container or closure-environment redesign. In particular, a `List<Secret>` stores opaque pointers in scanned `CapVal` entries; the secret payload itself remains a separate kind-2 allocation.

### 17.5 Required adversarial tests

- Nested closure captures a function parameter; outer closure is returned; repeated forced collections; inner closure remains valid after creator returns.
- Nested closure captures a binding that the outer closure itself captures from its creator; verify both environment links and no stack reference.
- Shadowed variables with the same spelling produce distinct captures and deterministic layouts.
- Capture a scalar, then reassign the original local; closure sees the creation-time scalar value.
- Capture a reference to a mutable object, mutate through a second alias, and verify the closure observes the mutation.
- Reassign the original reference variable to a different object; closure continues to refer to the originally captured object.
- Reject direct `Grant<P>`, optional `Grant<P>?`, collection-wrapped `Grant<P>`, and any generic wrapper whose concrete substitution contains Grant.
- Reject a nested closure that captures a Grant even if the enclosing closure does not otherwise expose it; reject an outer closure that must transitively retain a grant to construct the inner closure.
- Accept a closure in a protected function that does not capture the Grant and does not use it after the protected call.
- Capture a Secret through a struct/list/enum path; force collections and verify all intermediate objects remain reachable and the secret is wiped only after the complete graph becomes unreachable and a collection occurs.
- Verify capture ordering and generated output are deterministic across bootstrap, GCC/Clang and `-O0`, `-O2`, `-O3`.

These tests should be added when closure syntax and runtime support land; they are acceptance requirements, not claims about current closure implementation.


## 18. Bounded, cycle-safe Grant-containment analysis

The recursive Grant rule in sections 6 and 17 must be implemented as one compiler-owned semantic predicate, not as several ad hoc recursive checks over surface syntax. A conceptual interface is:

`grant_status(Type, SubstitutionEnvironment) -> ContainsGrant | ProvenGrantFree | Unknown`

The three outcomes are intentionally distinct. Unknown is never silently treated as Grant-free.

### 18.1 Resolve complete storage graphs

- Resolve nominal types by canonical declaration identity (`DeclId`), not short name.
- Inspect every field of a struct and every payload field of every enum variant.
- For generic declarations, apply the complete substitution before inspecting the instantiated storage graph.
- Traverse optional and collection constructors, generic arguments and nested function/closure environment types wherever those can contain stored values.
- For opaque, foreign or otherwise uninspectable layouts, return Unknown unless a trusted, explicit compiler contract proves the relevant property. Do not infer safety from the absence of visible Grant arguments.

### 18.2 Generic abstract and concrete obligations

A type variable is not implicitly Grant-free. If a generic body stores, returns, captures or otherwise lets a type parameter cross an escape boundary, its abstract check must establish a Grant-free obligation from declared bounds or a compiler-defined structural property. Otherwise reject the template at the declaration or defer only the concrete-dependent operation under a clearly specified rule that cannot permit an unchecked escape.

Concrete substitution must re-run the predicate over the complete resolved storage graph. This must reject a Grant hidden several nominal and generic layers below the apparent outer type. Generic helpers that only borrow or pass a Grant locally may remain valid where their signatures and protected-effect rules prove non-escape.

### 18.3 Recursive types, memoisation and bounded work

The analysis must terminate on legal recursive nominal types. Use memoisation keyed by canonical instantiated type identity, with explicit in-progress and completed states:
- Encountering an in-progress node identifies a recursive edge; it is not by itself evidence of Grant or proof of Grant-freedom.
- A completed node may reuse its established result.
- A Grant discovered anywhere in a reachable storage path makes the containing type ContainsGrant.
- A recursive strongly connected component is ProvenGrantFree only after every reachable field edge has been analysed and no unresolved/opaque edge remains.

The traversal must consume the same deterministic global type-node/work budget as substitution and instantiation analysis. Exhaustion produces a normal bounded diagnostic; it must not cause unbounded recursion, stack overflow or an optimistic Grant-free result.

### 18.4 One predicate at every escape boundary

Use the same semantic predicate for function returns, struct and enum storage, constants, collection insertion/storage, closure captures and environments, nested closures, and any future task/async capture or heap allocation. Do not maintain a weaker closure-only or collection-only approximation.

### 18.5 Required adversarial tests

- Mutually recursive nominal types with no Grant are accepted and terminate.
- Stable recursive generic structures such as `Node<T> { List<Node<T>> children; }` are accepted when the complete instantiated storage graph is Grant-free.
- A Grant hidden several nominal and generic layers down is rejected at every escape boundary.
- A recursive nominal cycle with a Grant on one reachable branch is rejected regardless of declaration or traversal order.
- An unresolved type variable is not accepted as Grant-free at return, storage, collection or closure-capture boundaries.
- A generic helper that uses a Grant locally without storing, returning or capturing it remains accepted when its effect contract proves non-escape.
- Opaque/foreign layouts without a trusted Grant-free contract produce Unknown and are rejected at escape boundaries.
- Memoisation distinguishes in-progress recursion from completed safe results and remains deterministic across declaration/import order.
- Deep and mutually recursive graphs exhaust the configured work budget with a stable diagnostic, without stack overflow or unbounded compiler work.

These are acceptance requirements for the future checker, not claims that the predicate or generic/closure features currently exist.


## 19. Concrete implementation scope, orphan ownership and protected interface effects

The v0.5 interface proposal must settle implementation scope and method effects before the checker or static-dispatch lowering is implemented. These are security and determinism requirements, not syntax preferences.

### 19.1 Recommended v0.5 scope: concrete impl heads only

For the initial milestone, require every implementation head to be fully concrete after ordinary type-name resolution. Explicitly exclude generic/blanket implementations, impl-head type variables, and wildcard patterns. Generic functions and generic types may still use interface constraints: after substitution, the concrete type must have one matching concrete implementation.

This restriction means a generic nominal type such as `Box<T>` cannot provide one blanket interface implementation for all `T`. That limitation must be documented, and concrete instantiations may only satisfy a bound where a matching concrete impl exists. Do not silently expand one generic impl into an open-ended family of instances.

Generic impls can be considered in a later milestone after declaration identity, ownership and overlap checking are implemented and tested.

### 19.2 Orphan ownership and coherence boundary

- An impl is permitted only when its declaring module owns either the interface declaration or the target nominal type declaration.
- Built-in primitive types and prelude interfaces require an explicit, fixed ownership/extension rule. Do not let arbitrary user modules implement a foreign prelude interface for a foreign primitive by accident.
- Resolve interface and target identities to canonical declaration identities before checking ownership or duplicates.
- Check all concrete impls in the root module's complete canonical transitive import closure as one coherence set. Import aliases, duplicate paths and source order must not change the result.
- Two impl declarations for the same resolved interface/target pair in that closure are a deterministic error. Do not choose by declaration order.
- An unrelated module not in the compilation closure must not affect the current compilation's impl set. If a future package/link model combines independently compiled units, it must define and repeat coherence checks at that boundary.

### 19.3 Protected interface methods carry explicit effects

An interface method contract must represent protection as part of the callable method identity/contract, not merely as an implementation detail discovered after method lookup. For a protected method, specify the policy identity and corresponding `Grant<P>` parameter position in the interface declaration. The implementation must match the policy and grant position exactly.

At a generic call site:
- the caller must provide the exact `Grant<P>` required by the interface contract;
- `Grant<Q>` is not interchangeable with `Grant<P>`, even if policies have structurally identical parameters or bodies;
- interface satisfaction does not create ambient privileged context;
- the selected concrete implementation is revalidated against the interface effect contract after substitution and before code generation;
- the implementation body is checked under the same protected-function rules as an ordinary protected function, including policy-role binding and revalidation of policy arguments.

An implementation must not weaken a protected requirement, strengthen an unprotected interface method into a protected implementation, substitute another policy, or move the grant to a different argument position. The language may choose a more concise surface syntax, but the typed interface contract must retain these facts explicitly.

### 19.4 Required adversarial tests

- Reject generic/blanket impl declarations in v0.5 with a direct diagnostic; accept concrete impls for concrete instantiations of generic nominal types.
- Reject a foreign-interface/foreign-type impl; accept an impl when the module owns either side.
- Reject duplicate concrete impls reached through different paths or aliases in one import closure, independent of source order.
- Confirm an impl in an unrelated, unimported module does not affect the compilation.
- Confirm prelude/primitive extension follows one explicit rule and cannot be claimed by arbitrary modules.
- Reject a protected interface call without a grant and reject `Grant<Q>` where `Grant<P>` is required.
- Reject implementation/interface protection mismatches in both directions, wrong policy identity, and wrong grant parameter position.
- Verify a generic caller cannot gain privileged context from an interface bound; the correct grant is required at the call site and the concrete method body is checked as protected.
- Verify concrete target selection and effect revalidation are deterministic across import/declaration order and happen before any C is emitted.

These requirements complement the generic abstract/concrete checking gates and the bounded Grant-containment analysis in sections 15 and 18.


## 20. Recursive public-API closure and visibility through generic abstractions

The proposal's rule that a public declaration may not expose a private type is necessary but underspecified. Once generic bounds, interfaces, protected methods and static implementation lookup exist, visibility must be checked over the complete semantic API surface, not only the spelling of the outermost parameter and return types.

### 20.1 Define the exported declaration closure

For every public declaration, compute a finite, cycle-safe closure of all declarations that a caller must know, name, construct, inspect, satisfy or invoke to use that API. At minimum include:

- Function and method parameter types, return types, receiver types, and every nested generic argument and optional/collection/function-type component.
- Generic parameter bounds and every referenced interface and interface method contract.
- Every nominal struct field type and enum variant payload type that is externally accessible under the language's field/variant access rules.
- Types and policy identities referenced by protected method/function contracts, including the exact `Grant<P>` policy argument and grant parameter position.
- Public constant types and any nominal declarations needed to interpret their values.
- Any declaration reached recursively through the above types, including nested generic arguments; do not stop at the first public outer type.

A public signature such as `PublicBox<PrivateRecord>` is not API-closed merely because `PublicBox` itself is public. Likewise, a public generic function with a private interface bound or a protected method whose policy is private leaks an unnameable dependency.

The closure algorithm must use resolved declaration identity, not short names, and must terminate on recursive nominal types. Unknown or unresolved declarations fail closed with a visibility diagnostic; they are not treated as public.

### 20.2 Separate type visibility from member visibility

The compiler's first member-visibility slice introduces `private` struct fields and `opaque struct` declarations (implementation proposed in [PR #360](https://github.com/DavidFernee/Capstan/pull/360)). Source-file identity is preserved on AST nodes through import loading and checked at every field read, write and struct-literal construction.

- A field is accessible and initialisable only in the source file that declares its struct, unless it is marked `public` (since 27 December 2026; unmodified fields were public before). `private` states the default.
- Every field of an `opaque struct` is private, and marking one `public` is an error. A different source file cannot construct an opaque value with a struct literal, even if the type has zero fields; construction must pass through code in the defining module.
- External diagnostics must not reveal private field names through suggestions or missing-field enumeration.
- Private methods, friend declarations, top-level private declarations and enum-variant payload visibility are not implemented by this slice.

This is a representation boundary, not a complete ownership or refinement discipline. Opaque values remain reference types and may be aliased; code in the defining module remains responsible for preserving semantic invariants. Affine/linear ownership, borrowing/lifetimes, typestate, and proof that constructors preserve invariants remain separate requirements. For a public non-opaque struct, its public fields and their types remain part of the externally visible API; private fields are excluded from the caller-visible field set.

### 20.3 Generic inference must not bypass visibility

Visibility checks apply after name resolution and type inference as well as at explicit source references. A caller must not gain access to a private type by omitting a type argument, relying on inferred return types, selecting an overload/implementation indirectly, or passing a public wrapper whose substituted arguments contain private declarations.

If a public generic API's constraints or substituted concrete type require a private declaration, reject the use at the call site with a deterministic diagnostic. Do not expose private declaration details in diagnostics beyond the minimum needed to identify the inaccessible API boundary.

### 20.4 Interface implementations are part of the API contract

The design must decide whether an implementation in an imported module is visible to all importers in the compilation closure or only within its declaring module. This is not merely an implementation detail: public generic functions may require a concrete implementation to satisfy an interface bound after substitution.

For v0.5, specify explicitly:
- Whether impl declarations have public/private visibility and what syntax marks an exported impl.
- Whether an exported impl may mention only public interface and target types.
- Whether an unexported impl may satisfy a bound outside its declaring module.
- How orphan ownership and coherence interact with impl visibility.
- Whether a public generic function's bounds are satisfiable only from exported impls in the caller's compilation closure.

A conservative model is to make impl visibility explicit, allow private impls only for use inside their declaring module, and require an exported impl for cross-module satisfaction. An exported impl must itself be API-closed: its interface, target, method signatures, protection effects and any public constraints must not depend on private declarations.

### 20.5 Required adversarial tests

- Reject a public function whose nested parameter or return type contains a private nominal type, including `PublicBox<Private>` and deeper nesting.
- Reject a public generic function with a private interface bound, private constraint dependency or private protected policy.
- Reject an exported struct or enum whose externally accessible field/variant payload contains a private type under the chosen member-visibility model.
- Reject a public method exposing a private type through its receiver, parameter, return type or protected effect.
- Reject a public constant whose declared type is private.
- Verify recursive public types terminate in closure analysis and are accepted only when every reachable exposed dependency is public.
- Verify inference cannot instantiate a public generic API with a private type to bypass visibility.
- Verify private impls do not satisfy external generic bounds if the chosen model makes impl visibility explicit; verify exported impls do.
- Verify a private implementation detail that is not part of any public signature or exported impl remains usable internally without being accidentally exported.
- Verify diagnostics are deterministic under import order and aliases and do not crash on unresolved or cyclic declaration graphs.

These are design and acceptance requirements, not claims that v0.5 visibility or generic checking is implemented.


## 21. Deterministic generic inference, qualifier preservation and call grammar

The v0.5 proposal permits inference from value arguments when there is exactly one solution, but does not define the unification relation, conflict handling, interaction with existing assignability conversions, or concrete call grammar. These are required for a sound implementation.

### 21.1 Define inference as structural unification, not assignability

For v0.5, use a deliberately narrow algorithm:

1. Resolve the generic function and its declared type-parameter binders before examining arguments.
2. Type-check each value argument exactly once under the ordinary left-to-right evaluation rules.
3. Unify each formal parameter type with its corresponding actual argument type structurally. A type variable binds to one complete actual type; constructors and nominal declaration identities must match recursively.
4. Repeated occurrences of one type variable must produce exactly the same type identity. Conflicting deductions are an inference error, not a choice of a common supertype.
5. Generic arguments are invariant. Do not use assignment conversions, optional lifting, text conversions, interface satisfaction or method-name coincidence to invent a unification result.
6. Reject an unconstrained type variable. Do not infer from the expected return type, later use of the result, ambient context, runtime values or the set of currently available implementations.
7. After all type variables are uniquely bound, substitute the complete type vector, validate every declared interface obligation and visibility rule, and only then select concrete implementations and check the instantiated body.
8. If inference is ambiguous or conflicting, require explicit type arguments or reject the call. Never select a result based on declaration/import order.

The design should state how receiver types contribute to method inference. If they do, use the same structural rule and include the receiver as a specified inference input; do not let method lookup create a second, less constrained inference path.

### 21.2 Preserve security and nominal qualifiers

Inference and substitution must preserve the exact type constructor and nominal identity at every node. In particular:

- `Tainted` must never infer as trusted `string`, nor the reverse.
- `Secret`, `Html` and `LogText` remain distinct and cannot be erased or widened by inference.
- `Grant<P>` retains the exact resolved policy declaration identity; matching policy spelling is insufficient.
- Generic nominal arguments preserve exact declaration identity and invariance.
- Optional lifting, where allowed by ordinary assignment, occurs only after inference has produced a complete type vector; it must not weaken the unification relation.
- Interface constraints do not grant conversion or subtyping. They establish only the explicitly declared operations for the exact substituted type.

The same canonical type identity must drive inference, substitution, constraint lookup, implementation selection, visibility and security checks. Diagnostic type strings are not identity keys.

### 21.3 Make explicit type-argument syntax unambiguous

The proposal says explicit type arguments are available but gives no call-site grammar. The parser already uses `<` and `>` as expression operators and adjacent `>` tokens also form shifts and nested type closers. Choose and document a grammar that does not reinterpret ordinary comparisons.

A conservative option is a visibly distinct turbofish form, for example `identity::<int>(7)`, with a dedicated parser production. If the design instead chooses `identity<int>(7)`, require token-aware lookahead and prove that expressions such as `a < b`, `a < b > (c)`, nested generic calls, shifts and chained comparisons retain their existing parse. Do not rely on whitespace conventions.

Specify whether all type parameters must be supplied explicitly or whether a trailing subset may still be inferred. The simpler v0.5 rule is all-or-none explicit arguments, with exact arity and no partially specified lists.

### 21.4 Required adversarial tests

- Infer a single type variable from one argument and from nested generic parameter types.
- Reject conflicting repeated deductions, including `T` appearing in two argument positions with different actual types.
- Reject inference from an expected return type, later assignment, method-name coincidence or a merely available impl.
- Reject unresolved/ambiguous type variables and wrong explicit type-argument arity.
- Verify optional lifting is applied only after inference and cannot merge `T` with `T?`.
- Verify `Tainted`, `string`, `Secret`, `Html`, `LogText` and distinct `Grant<P>` identities never unify by widening or spelling.
- Verify generic constraints are checked after complete substitution and a missing/ambiguous concrete impl is rejected before code generation.
- Verify inference is independent of source/import order and does not speculate by evaluating arguments more than once.
- Parser tests cover the chosen explicit type-argument syntax, nested generic closers, `<` comparisons, `>` comparisons, shifts and malformed/partial argument lists.
- Verify the same call produces identical inferred type identities and diagnostics in bootstrap and self-hosted compiler runs.

These requirements specify acceptance criteria; they do not claim generic inference or the proposed syntax currently exists.


## 22. Interface-obligation resolution must be finite and exact

The proposal requires generic bodies to use only operations supplied by declared constraints and resolves interface implementations after substitution. It does not yet define the representation or resolution algorithm for obligations, especially when interfaces and bounds refer recursively to generic types.

### 22.1 Canonical obligation identity

Represent each required interface implementation as a canonical obligation over resolved declaration identities and fully substituted type arguments, conceptually `Implements(InterfaceDeclId, ConcreteTypeId)`. Do not key obligations by short interface/type names or rendered type strings.

For each generic instantiation:
- Substitute the complete type argument vector into every declared bound.
- Normalize and resolve the resulting interface and target identities.
- Require exactly one concrete implementation in the applicable coherence set.
- Reject zero matches and multiple matches before code generation.
- Cache only completed successful or failed results under a canonical key that includes the compilation/coherence context; never reuse an answer from a different root import closure.
- Revalidate method signatures, visibility and protected effects against the exact interface contract.

An interface bound is evidence only for the exact substituted type/interface pair. It does not provide a conversion, structural duck typing, or ambient permission to call methods not declared by the interface.

### 22.2 Bound and interface recursion

Specify whether interfaces may extend other interfaces, whether one bound can imply another, and whether associated types/default methods are in scope. The conservative v0.5 choice is to exclude interface inheritance, associated types and default methods; each bound then creates one explicit concrete obligation and each impl supplies the complete declared method set.

Even with that restriction, recursive type references and recursive generic bounds must not cause unbounded resolution. Detect an obligation already in progress using its canonical key. A repeated in-progress obligation is not automatically proof of satisfaction: reject unsupported recursive obligation cycles with a deterministic diagnostic unless the language defines a sound, terminating coinductive rule and tests it.

Do not permit impl bodies to satisfy their own interface obligations by recursively selecting the impl currently being checked. Impl validation must be a separate phase that checks the complete method set and exact signatures without executing or recursively dispatching through the implementation under validation.

### 22.3 Generic bounds are lexical contracts

A generic declaration may rely only on bounds declared by its own type-parameter binders and on language-defined universal operations. It must not inherit constraints from whichever concrete instantiation happens to be compiled first, from another function's call context, or from a private implementation visible only in a different module.

If generic nominal types can declare bounds, specify whether those bounds are required at construction, field access, method invocation or all uses. If v0.5 does not support bounds on generic struct/enum declarations, state that explicitly; do not let method bodies on `Box<T>` assume unexpressed capabilities of `T`.

### 22.4 Required adversarial tests

- Resolve one concrete obligation and reject zero or duplicate implementations.
- Verify obligation keys distinguish same-spelled declarations from different modules and distinct policy/interface identities.
- Verify a generic function's obligation is resolved only after full substitution and against the correct root import closure.
- Reject attempts to use an implementation not visible under the chosen impl-visibility rule.
- Verify an interface bound exposes only its declared methods and never authorises method-name-based structural dispatch.
- Reject unsupported recursive obligation cycles deterministically without stack overflow or accidental success.
- Verify impl validation cannot recursively use the impl being defined to prove itself.
- Verify interface inheritance, associated types, default methods and generic nominal bounds follow explicit supported/excluded decisions.
- Verify cache results do not leak between separate compilation roots with different imported implementation sets.

These are acceptance requirements for future interface checking and static dispatch, not claims that the machinery currently exists.


## 23. Result propagation semantics and typed control-flow lowering

The proposal's exact-error-type rule is a strong starting point. The language contract must additionally define expression grammar, evaluation order, propagation scope and lowering. A postfix `?` is a control-flow edge, not merely a value conversion.

### 23.1 Expression grammar and precedence

Define `?` as an expression-only postfix operator in the postfix-expression grammar, alongside member access, calls and indexing. It binds more tightly than every unary, binary and conditional expression operator and associates left-to-right with other postfix operators. Parentheses group the expression before propagation. It is not a general expression suffix on a type, statement or declaration.

The parser must distinguish this use from the existing optional-type suffix in `parse_type`. It must reject malformed forms such as a missing operand, repeated propagation with no intervening Result expression, or use in a syntactic position that is not an expression. The design must give examples of chained calls/indexing and nested expressions so precedence is not left to parser implementation.

### 23.2 Exact propagation typing

For an operand of type `Result<U, E1>` inside a function whose declared return type is `Result<T, E2>`:

- Require exact resolved identity equality `E1 == E2`; no assignability, optional lift, interface conversion, coercion or user code is permitted on the error path.
- The success expression has type `U`, subject only to ordinary typing of the surrounding expression.
- The failure edge returns the same `Err(error)` payload from the current function without wrapping, converting, logging, swallowing or retrying it.
- Reject use in a non-Result-returning function, in a function with a different error type, or where the enclosing return type is not exactly a supported `Result<T,E>` instantiation.
- Define whether `Result<void,E>` is supported. If supported, define the success payload representation and statement/expression rules; if not, reject it explicitly rather than relying on backend special cases.

The equality check must use canonical resolved type identity, including module identity and generic substitutions, not source spelling.

### 23.3 Propagation target and nested callable boundaries

Propagation targets the innermost enclosing function body whose return type is being checked. A nested block, conditional, loop, match arm or ordinary expression does not create a new propagation target. When closures are added, a closure body is a new callable boundary: `?` inside it targets the closure's declared/inferred return type, never the function that created it. A nested function similarly owns its own return type.

The language must not allow `?` inside a policy, test-only callback or other callable-like construct to escape to an outer function. Each construct must either define a Result return contract or reject propagation.

### 23.4 Evaluation and control-flow requirements

Evaluate the operand exactly once, in the ordinary left-to-right order, before inspecting its variant. On `Ok`, extract the payload and continue with the surrounding expression. On `Err`, return immediately from the current callable with the unchanged error payload. No later operand, argument, index, method call or side effect in the enclosing expression may execute after the failure edge.

Represent the success and failure paths explicitly in typed control flow (or a rigorously equivalent ANF/CFG form). Do not implement `?` as an untyped textual macro or a C expression whose evaluation order depends on compiler extensions. The generated failure edge must be an ordinary typed return, visible to return-path analysis and code review. Ensure temporaries and GC roots keep pointer-bearing operand/error payloads alive across lowering.

### 23.5 Required adversarial tests

- Success and failure propagation from direct calls, nested calls, method calls, indexing and parenthesised expressions.
- Multiple `?` operators in one expression; verify left-to-right order and exactly-once evaluation.
- Verify later call arguments and side effects do not execute after an earlier operand propagates an error.
- Exact error identity succeeds; distinct nominal error types with the same short name fail; generic substitutions preserve exact error identity.
- Reject propagation in void/non-Result functions, mismatched error types, policies, tests and other unsupported callable contexts.
- Verify nested blocks, loops and match arms propagate to the enclosing function; when closures arrive, verify propagation stays inside the closure.
- Verify `Result<void,E>` follows the explicit supported/excluded decision.
- Verify both success and failure paths satisfy definite-return and reachability analysis.
- Verify pointer-bearing success/error payloads remain GC-reachable during and after lowering.
- Verify parser precedence and malformed postfix cases, including interaction with optional type suffixes.
- Verify emitted C is warning-free and behaviour is identical under supported GCC/Clang optimisation levels.

These requirements define the acceptance contract; they do not claim `Result` or `?` is implemented in the current compiler.

## 24. Compiler phase barriers: no partially checked generic or Result code reaches C

The design states that code generation consumes only fully checked concrete instantiations. This must be an enforceable compiler invariant, not an informal ordering convention.

### 24.1 Explicit phase state

Use a distinct checked-program/instantiation representation or explicit phase marker. A concrete instantiation may become codegen-eligible only after all of the following have succeeded:

1. Type substitution completed with no unresolved type variables.
2. All substituted signatures, fields, enum payloads and bodies type-check.
3. All generic bounds and concrete interface obligations resolve uniquely.
4. Module visibility and exported API closure checks pass.
5. Grant containment and every security qualifier/taint/secret rule pass after substitution.
6. Exhaustiveness, definite-return, Result propagation and other control-flow checks pass.
7. Resource budgets have not been exceeded and all generated names/layout identities are canonical and collision-checked.

A failure in any instantiation invalidates the compilation's code-generation eligibility. Do not emit a subset of C files or functions and then report a later semantic failure as though the output were usable.

### 24.2 Whole-program emission barrier

The current `compiler/main.cap` already prints diagnostics and checks `error_count` before calling `generate` or `write_file`; it also builds the generated C as a complete string before writing it. Preserve this useful baseline invariant when adding generic instantiation: complete discovery and validation of the full root compilation closure and all reachable required instantiations before calling `generate`, and complete generation before opening or truncating the final C output path.

If future code generation is streamed, write to a temporary file and atomically publish it only after successful completion, with cleanup on failure. The current direct `write_file` path should also be reviewed for I/O-failure behaviour so an unsuccessful write cannot leave a truncated previously valid output.

The compiler must not let declaration order affect whether an instantiation is checked before emission. Interface lookup, generic recursion discovery and visibility analysis must be complete before code generation starts.

### 24.3 Determinism and resource accounting

All instantiation and obligation queues must have deterministic ordering based on canonical declaration/type identities, not hash-map iteration or import order. Enforce one aggregate resource budget across the entire compilation in addition to per-template depth/count limits: total unique instantiations, total substituted type nodes, total obligation resolutions and total checker work. Budget exhaustion is a normal diagnostic and must leave no published partial output.

### 24.4 Required adversarial tests

- A valid early instantiation followed by an invalid later instantiation produces no final C output.
- A generic function body that is abstractly invalid is rejected even if no current call instantiates it.
- A later concrete instantiation exposing a hidden error prevents all code emission.
- An unresolved interface obligation, private-type leak, Grant escape or Result control-flow error prevents output.
- Resource exhaustion at each aggregate budget boundary is deterministic and leaves no partial output.
- Permuting source/import order produces identical instantiation order, diagnostics and generated C.
- Bootstrap and self-hosted compiler agree on phase transitions and emission eligibility.
- A failed compile preserves any previously published output rather than truncating it before validation completes.

These are compiler acceptance gates, not claims about the current implementation.


## 25. Generic Result storage must preserve Grant non-escape and payload security

`Result<T,E>` is proposed as a generic enum, so its `Ok(T)` and `Err(E)` payloads are ordinary enum storage. The existing language forbids grants in enum values, struct fields, collections, constants and function returns. Generic substitution must not create a loophole around those existing lifetime rules.

### 25.1 Apply storage policy after substitution

For every concrete `Result<T,E>` instantiation, recursively evaluate both substituted payload types using the same bounded, cycle-safe Grant-containment predicate required elsewhere:

- Reject `Result<Grant<P>,E>` and `Result<T,Grant<P>>`.
- Reject nested forms such as `Result<List<Grant<P>>,E>`, `Result<T,PublicBox<Grant<P>>>` and any nominal field path that reaches a Grant.
- Reject `Result<..., ...>` when either payload's Grant status is Unknown; unknown is not proof of grant-freedom.
- Apply the same rule to user-defined generic enums and structs, not just the standard `Result` declaration.
- Do not special-case `Result` as safe because propagation returns its Err branch unchanged.

This is a storage/lifetime rule, not merely a restriction on using `?`. A value may be constructed, returned, passed or nested without ever applying postfix propagation, so all construction and storage boundaries must enforce it.

### 25.2 Preserve non-Grant payload qualifiers and reachability

Substitution must preserve the exact payload type and existing security semantics. In particular, it must not widen `Tainted` to `string`, reinterpret `Secret` as printable data, or merge `Html`/`LogText` with ordinary strings. If Secret is permitted as a Result payload, its allocation and wipe-on-reclamation rules remain in force through enum construction, matching, return and propagation. Any pointer-bearing enum payload must remain visible to the GC.

### 25.3 Required adversarial tests

- Reject direct Grant in either Result payload position.
- Reject Grant nested under collection, optional, struct, enum and multiple generic layers.
- Reject unresolved/opaque payload layouts whose Grant status is Unknown.
- Verify the same recursive predicate is used for user-defined generic enum/struct storage, constants, collection elements, returns and closure captures.
- Verify `Result<Secret,E>` and `Result<T,Secret>` preserve Secret restrictions and GC reachability if those instantiations are supported.
- Verify Tainted/Html/LogText payloads retain exact qualifiers through Ok, Err, match and `?`.
- Verify error propagation does not create a Grant escape or bypass the normal return/storage checks.

These are acceptance requirements for generic enum substitution and Result; they do not claim either feature is implemented.


## 26. Generic enum constructors must agree with the inference contract

The proposed `Result<T,E>` exposes a concrete inference edge case. A constructor for `Ok(T)` observes only `T`; a constructor for `Err(E)` observes only `E`. Neither payload uniquely determines the other type parameter. If generic inference is based only on value arguments and does not use expected return types, both constructors are underdetermined unless the caller supplies the missing type argument.

### 26.1 Choose one explicit rule

For v0.5, prefer requiring explicit type arguments whenever variant payloads do not determine every generic enum parameter. Using the proposed turbofish direction from section 21, the syntax could be:

```capstan
Result::<int, ReadError>.Ok(42)
Result::<int, ReadError>.Err(err)
```

The exact surface grammar may differ, but it must resolve the enum declaration and its full type-argument vector before variant lookup. Do not infer the missing parameter from an enclosing variable declaration, function return type, later match, or other expected-type context unless the language separately specifies and tests that as a distinct inference feature.

If the design chooses contextual inference for enum constructors instead, document it as an explicit, bounded exception to the general inference rule: define the source of the expected type, ambiguity/conflict handling, visibility checks and exact qualifier preservation. Do not leave this as implementation discretion.

### 26.2 Constructor and pattern identity

- Resolve a variant constructor against the exact generic enum declaration identity and concrete argument vector.
- Check each payload against the corresponding fully substituted variant field type.
- Reject wrong arity, missing generic arguments, excess arguments and any unresolved type parameter.
- Pattern matching derives the concrete enum arguments from the scrutinee type; it must not independently infer or widen them from pattern bindings.
- Variant names with the same spelling in different enum declarations must remain distinct.
- The generic enum constructor path must apply the same Grant-containment and visibility checks as any other enum construction.

### 26.3 Required adversarial tests

- Construct both `Ok` and `Err` with explicit full generic arguments.
- Reject `Ok(value)` and `Err(error)` when a generic argument remains underdetermined under the chosen rule.
- Verify no expected-return-type or later-assignment inference occurs accidentally.
- Verify explicit constructor arguments preserve `Tainted`, `Secret`, `Html`, `LogText` and nominal error identities exactly.
- Reject wrong enum identity, arity and payload type after substitution.
- Verify pattern bindings inherit the exact concrete payload types from the scrutinee.
- Verify generic enum constructors cannot store Grant directly or through nested payload types.

This is a design and acceptance requirement; it does not claim generic enum construction exists in the current compiler.


## 27. Two mandatory validation passes for generic templates

The design currently requires generic bodies to use only operations supplied by declared constraints and says concrete instantiations are checked after substitution. These are distinct obligations. Define two mandatory validation passes so an uninstantiated invalid template is rejected, while a valid abstract template is not rejected merely because its parameters are not yet concrete.

### 27.1 Abstract template validation is unconditional

Validate every generic declaration in the root compilation closure, whether or not any call instantiates it. Build a lexical type-variable environment for each generic binder. Each variable has stable identity (declaration identity plus parameter ordinal), its declared bounds, and its source location.

During this pass:

- Check declaration syntax, binder uniqueness/scope, generic arity, well-formed parameter and return types, field and enum payload declarations, and all body control-flow rules that do not require concrete layout.
- Type-check expressions symbolically. A type variable supports only language-defined universal operations and operations explicitly supplied by its declared bounds. A concrete type's accidental methods or an implementation visible only at a later call site must not add capabilities to the template.
- Resolve calls to other generic declarations using their declared signatures and bounds. A caller may discharge a callee's interface requirement only from a matching lexical bound or a concrete, statically known type—not from an arbitrary future instantiation.
- Require every type variable appearing in a public or private signature to be in scope and every bound to reference a valid interface and well-formed type expression.
- Check return paths, unreachable code, pattern structure, Result propagation shape, and other type-independent control-flow properties in the abstract body.
- Run the recursive Grant-containment analysis symbolically. A type variable is not presumed Grant-free. A template that stores, returns or captures an unconstrained variable must either carry a formally specified Grant-free constraint or be rejected at that boundary.
- Do not execute implementation lookup by guessing a future concrete type. Record symbolic interface obligations only where the language semantics explicitly allow a generic bound to justify them.

A template with no instantiations is still checked. Dead code elimination or monomorphisation reachability must never suppress declaration-level validation.

### 27.2 Concrete instantiation validation is additional, not substitutive

For every canonical concrete instantiation:

1. Substitute all type variables capture-avoidantly using the resolved type-identity environment.
2. Reject any unresolved variable or malformed substituted type.
3. Re-check the complete instantiated signature, fields/payloads and body under the concrete environment.
4. Resolve every recorded interface obligation to exactly one visible concrete implementation in the root coherence closure.
5. Re-run visibility/API closure, Grant containment, taint/Secret/contextual-output checks, enum exhaustiveness, definite-return, Result propagation and closure-capture checks against the substituted types.
6. Confirm that the concrete body uses no operation that was unavailable under the abstract template's declared bounds. Concrete substitution may discharge a bound; it must not retroactively grant the template extra source-level capabilities.
7. Mark the instantiation codegen-eligible only after all checks and global resource accounting succeed.

This second pass catches concrete layout, payload, implementation, qualifier and visibility facts that cannot be established abstractly. It must not make an invalid template valid merely because one selected concrete type happens to have a convenient method or property.

### 27.3 Keep the two diagnostic classes distinct

Diagnostics should identify whether failure belongs to the generic declaration itself or to a particular concrete instantiation. Template diagnostics point to the generic source location and binder/operation; instantiation diagnostics include the canonical concrete type arguments and the originating call chain, with bounded trace depth.

If an abstract check fails, report it once at the template and do not emit repeated copies for every attempted instantiation. If the abstract check succeeds but a concrete check fails, identify the instantiation and the substituted type path responsible. Diagnostic ordering must not depend on which call happened to discover the instantiation first.

### 27.4 Define the supported constraint surface

The design must say whether generic structs and enums can declare bounds in v0.5. The conservative initial choice is to support bounds on generic functions only and exclude bounds on generic nominal declarations until construction, field access, method calls, pattern matching and public API obligations are specified consistently. If nominal bounds are supported, define exactly when they are required and checked.

Also define whether generic bodies may use equality, inequality, formatting, copying, destruction or other built-in operations on an unconstrained `T`. Do not let implementation convenience silently turn these into universal operations. Each operation must either be explicitly universal with defined semantics or be provided by a declared interface bound.

### 27.5 Required adversarial tests

- An invalid generic body is rejected even when no call instantiates it.
- A generic body that calls a method available only on one current concrete caller type is rejected without a matching declared bound.
- A generic body calling another generic function succeeds only when its lexical bounds discharge the callee's obligations.
- An unused/unconstrained type parameter is rejected where inference or well-formedness requires it.
- A generic body with an unconstrained type variable cannot store, return or capture it if Grant-freedom is not proven.
- A valid abstract template instantiates for two different concrete types satisfying the same bound, with no dependence on call order.
- A concrete instantiation exposing a nested Grant, qualifier mismatch, private-type leak, missing impl or invalid Result error type fails even though abstract validation passed.
- A concrete type with extra methods cannot make an otherwise invalid abstract template pass.
- A failed instantiation does not cause repeated or order-dependent template diagnostics.
- Stage-0 and self-hosted compilers agree on abstract and concrete acceptance/rejection.
- Fuzzed generic bodies cannot bypass abstract checking by remaining uninstantiated or unreachable.

These are acceptance requirements for generic template validation, not claims that the current compiler implements generic templates or either validation pass.


## 28. Grant-freedom is a sealed type property, not an ordinary interface

The abstract validation rule that a type variable is not presumed Grant-free needs a usable and enforceable contract. Generic containers and wrappers may store a type parameter whose concrete argument contains a Grant several nominal fields deep. A surface-level check that only rejects a parameter syntactically equal to `Grant<P>` is insufficient.

### 28.1 Define a compiler-owned GrantFree predicate

Define a compiler-owned, sealed property such as `GrantFree<T>` (the spelling is illustrative). It is not an ordinary user-implementable interface and cannot be satisfied by a user-written `impl`. Its proof is the same bounded, cycle-safe structural analysis defined in section 18:

- Primitive and explicitly approved runtime types have compiler-defined results.
- A nominal struct/enum is Grant-free only if every relevant field/payload is recursively Grant-free after substituting its concrete arguments.
- A collection/wrapper is Grant-free only if every stored type argument is Grant-free.
- A direct Grant, a nested Grant, an unresolved type variable, an unsupported opaque layout or exhausted analysis budget is not proven Grant-free.
- The result is tied to canonical nominal/type identity and the concrete substitution; it cannot be reused for a different instantiation or compilation context.

This property must not be forgeable by declaring an interface with the same name, adding an impl, or importing a purported trusted implementation.

### 28.2 Require proof at generic storage boundaries

Any generic declaration that stores a type parameter in a field, enum payload, collection, constant, returned aggregate or closure environment must establish Grant-freedom for that parameter. The compiler may express this as an explicit sealed bound on a generic function parameter, or as a synthesized obligation attached to the storage-bearing nominal declaration. The design must choose one consistent representation and explain how callers discharge it.

For example, if `Box<T>` stores a `T` field, then constructing or accepting `Box<T>` in a generic body requires proof that `T` is Grant-free. A concrete `Box<Grant<P>>` or `Box<PublicRecordWithGrant>` must be rejected. A generic helper that constructs `Box<T>` must carry the sealed obligation; it cannot rely on whichever concrete caller eventually instantiates it.

Do not impose this property on a purely transient, non-stored type variable unless a separate boundary requires it. In particular, keep the rule aligned with actual Grant lifetime/escape boundaries rather than rejecting all generic computation involving an abstract type.

### 28.3 Do not confuse Grant-freedom with other qualifiers

Grant-freedom says nothing about whether a type is printable, trusted, safe for HTML, safe for logs, copyable, droppable or secret. Keep those properties independent. A `Secret` type may be Grant-free while still forbidden at ordinary text sinks. A `Tainted` type may be Grant-free while still requiring validation. No single broad marker trait should collapse these independent security dimensions.

### 28.4 Required adversarial tests

- A generic wrapper storing `T` requires the sealed Grant-free obligation.
- Reject direct `Box<Grant<P>>` and nested `Box<Record<Grant<P>>>`.
- Reject a generic helper that constructs/stores `Box<T>` without the required obligation, even if current call sites happen to pass safe types.
- Accept the same helper with a valid sealed obligation and safe concrete instantiations.
- Reject attempts to declare, shadow, implement or import a user-defined substitute for the compiler-owned property.
- Verify the proof traverses recursive and mutually recursive nominal layouts without nontermination.
- Verify Unknown layouts and analysis-budget exhaustion fail closed.
- Verify Grant-free proof does not make Secret printable, Tainted trusted, or Html/LogText interchangeable.
- Verify the property is recomputed or keyed by full canonical instantiated type identity and cannot leak across unrelated compilation roots.

This is a proposed compiler-owned type property and acceptance contract; it is not an implemented language feature.


## 29. Separate module identity prerequisites from later visibility enforcement

The v0.5 design's implementation order places module visibility at step 6, after generic type representation, generic instantiation and interface coherence. That order is safe only if "module visibility" means access-control enforcement alone. Stable module and declaration identity are earlier prerequisites for correct generic type identity, substitution, interface obligations, orphan checks, coherence and instantiation caching.

Split the work explicitly:

1. **Before generic type identity or interface coherence:** establish canonical source/module identity, deterministic declaration identity, import-closure membership and unambiguous name resolution. Type equality and canonical instantiation keys must use resolved declaration identity, not short names or source paths as ad hoc strings.
2. **Before cross-module API use is accepted:** implement private/public access checks, recursive public-signature closure, exported implementation visibility and private-type leak rejection.
3. **Before separately compiled modules or package linking:** repeat identity/coherence/API checks at the package/link boundary; do not assume per-invocation coherence remains globally sufficient.

The first stage is not the full visibility feature and need not require a package manager or re-export system. A minimal per-file module identity contract is enough, provided canonical path/symlink aliases, duplicate imports, qualified lookup and ambiguous unqualified names have deterministic semantics.

Do not allow the compiler to implement generic nominal identity using global short-name maps and plan to retrofit module identity later. Once substitutions, interface obligation caches, generated names or diagnostics have been keyed by those names, a later identity migration risks semantic collisions and invalid cache reuse.

### Required acceptance tests

- Two modules declaring same-spelled structs/interfaces/enums produce distinct nominal identities.
- The same canonical source imported through aliases/symlinks is loaded once under the chosen path policy.
- Distinct source files with same short declaration names resolve only through explicit qualification or deterministic ambiguity diagnostics.
- Generic substitution and instantiation keys distinguish same-spelled nominal types from different modules.
- Interface obligations, orphan checks and duplicate-impl detection use resolved declaration identity.
- Import-order permutations produce identical declaration identities, lookup results and diagnostics.
- Later visibility enforcement rejects private cross-module references and public API leaks without changing established nominal identities.

This is a dependency-order correction, not a requirement to implement the complete public/private module feature before generic parsing.


## 30. Bound-method lookup and static dispatch must be unambiguous

The interface example declares a method with an explicit `self` parameter, while the proposal says interface calls are statically dispatched. Define how a generic body selects and invokes that method. A type variable's bound is a lexical capability set; it is not permission to search arbitrary methods on the eventual concrete type.

### 30.1 Define the receiver and dispatch contract

For v0.5, choose one canonical call model and specify its lowering:

- Either interface methods are ordinary functions whose first parameter is the receiver, with a qualified call form such as `Comparable<T>.less(a, b)`; or
- Member syntax such as `a.less(b)` is supported and resolves only through a uniquely identified interface bound in the lexical environment.

If member syntax is supported, define exactly how the receiver contributes to inference, how the interface declaration is selected when multiple bounds expose the same method name, and whether inherent methods may shadow interface methods. The conservative rule is that a call in a generic body resolves to one interface method selected by its bound identity; same-name methods from unrelated interfaces require explicit qualification. No fallback to a concrete type's unrelated inherent method is allowed.

### 30.2 Check implementation method correspondence exactly

For each concrete `impl Interface<Args> for Target`, compare the complete resolved method contract after substituting interface arguments and the implementing target:

- Method identity is the interface declaration plus method declaration identity, not the short method name alone.
- Receiver position and receiver type must match the interface contract.
- Parameter count/order/types and return type must match exactly under the language's declared equality rule.
- Protected policy identity, Grant parameter position and any other security effect must match exactly.
- Visibility must make the method usable wherever the implementation is considered visible.
- Every required method is supplied exactly once; no extra method may satisfy a different interface obligation by name coincidence.

Static dispatch resolves one concrete implementation for the exact (InterfaceDeclId, ConcreteTypeId) obligation and emits a direct call to that implementation's resolved method symbol. The call must not become runtime lookup or silently select a method from another bound.

### 30.3 Required adversarial tests

- A generic function calls a method justified by one declared interface bound and succeeds.
- The same call without the bound fails even if every current concrete argument happens to have a same-named method.
- Two bounds with same-named methods require explicit disambiguation or are rejected as ambiguous.
- A concrete inherent method cannot shadow a bound-selected interface method in the generic body.
- Receiver inference follows the explicitly documented rule and does not introduce expected-result inference.
- Reject wrong receiver position/type, parameter order/type, return type, policy identity, Grant position or visibility in an impl.
- Verify generated dispatch is a direct call to the exact implementation method and is stable under import/declaration-order permutations.

These requirements specify static interface method dispatch; they do not claim interface or generic method dispatch exists in the current compiler.


## 31. Separate type-variable identity, nominal identity and display names

The current compiler's `Type` representation contains a kind, a string `name` and recursively nested `args`. Current `type_eq` compares kind, name and arguments. This is adequate for the present non-generic, flattened declaration model, but it is not a safe identity model for v0.5 generics or modules.

In particular, a type parameter cannot be identified by its spelling: two declarations may both bind `T`, and nested scopes or declarations may reuse that spelling. A nominal type cannot be identified by its short name: two modules may declare distinct `Record` types. A display string is not a canonical key. These are three different identity domains and must not share one string field.

### 31.1 Required resolved type representation

Before generic substitution or interface coherence is implemented, define distinct compiler-owned identities:

- **Nominal declaration identity (`DeclId`):** a resolved struct, enum, interface, policy or other nominal declaration. It is derived from the canonical module identity plus a deterministic declaration identity within that module. Source spelling and display path are metadata, not equality.
- **Type-variable identity (`TypeVarId`):** the identity of one binder, represented by its owning generic declaration identity plus its parameter ordinal (or an equivalent globally unique compiler identity). The parameter's spelling is retained only for diagnostics.
- **Type-constructor identity:** built-ins such as `List`, `Map`, `Grant` and optional have compiler-defined constructor identities and fixed arity/semantics. Do not represent them as arbitrary user nominal names.
- **Resolved type node:** a tagged node for primitive, nominal, type-variable, and built-in constructor forms. Nominal nodes refer to `DeclId`; type-variable nodes refer to `TypeVarId`; constructor nodes carry recursively resolved arguments.

The exact in-memory layout is an implementation choice, but equality and all semantic lookup must operate on these identities. Preserve a separate source/display name for diagnostics and generated readable names.

### 31.2 Substitution must be explicit and capture-avoiding

Define a substitution environment as a mapping from `TypeVarId` to fully resolved `Type`, not from parameter-name strings to types. Substitution must:

- Replace only the exact variable identity, never every occurrence with the same spelling.
- Recurse through every type constructor and nominal argument.
- Be total for a valid concrete instantiation; reject missing, duplicate or extraneous bindings and any free type variable left in a concrete type.
- Never mutate the generic template's shared AST/type nodes. Produce an independent resolved result or use an immutable representation.
- Preserve nominal declaration identity, security qualifiers, policy identity and constructor identity exactly.
- Avoid capture when nested generic declarations or future higher-ranked binders are introduced. If higher-ranked types remain out of scope, state that explicitly rather than leaving name-based substitution in place.

A template's abstract type variables must remain distinct from variables in a caller or nested template, even when all are spelled `T`.

### 31.3 Keep semantic equality, unification and display separate

Specify and implement separate operations for:

1. **Resolved type equality:** exact equality of primitive kinds, constructor identities/arguments, nominal `DeclId`/arguments and `TypeVarId`.
2. **Inference unification:** a bounded operation that binds only the permitted type variables under the exact invariant rules in section 21. It is not assignment compatibility.
3. **Assignability:** the existing narrowly defined relation (exact equality plus the specified optional lift), applied only after inference/substitution.
4. **Instantiation identity:** a canonical key containing the generic declaration identity and the complete ordered vector of resolved type arguments, with the relevant compilation/coherence context where required.
5. **Display formatting:** a human-readable string for diagnostics and C symbol construction. It must never be parsed back or used as a semantic cache/coherence key.

Do not use recursive diagnostic strings as cache keys. For recursive nominal layouts, the type node references the nominal declaration identity and its finite argument vector; field traversal follows declarations with a cycle-safe visited set. It must not recursively inline an unbounded nominal definition into the type key.

### 31.4 Required adversarial tests

- Two generic declarations each bind a parameter spelled `T`; their variables never compare equal or substitute for one another.
- A nested generic declaration reuses an outer parameter spelling; only the intended binder is substituted.
- Two modules declare same-spelled nominal types; equality, inference, cache keys and impl lookup keep them distinct.
- Two policies with the same short name retain distinct `Grant<P>` identities.
- A concrete instantiation with a missing or unresolved variable is rejected before code generation.
- Substitution is total, deterministic, non-mutating and independent of declaration/import order.
- Recursive nominal types produce finite canonical instantiation keys and bounded, cycle-safe field traversal.
- Diagnostic/display-name collisions do not merge types or cache entries.
- Fuzz and mutation tests exercise nested constructors, repeated variables, shadowed binders, wrong arity and deep substitutions under global work limits.

This section is an acceptance requirement for the proposed generic type system. The current compiler's name-based `Type` representation and structural `type_eq` do not yet provide these guarantees.


## 32. Generic declaration collection and checker-context isolation

The current checker begins `check_program` by registering top-level declarations, normalising parsed types, validating nominal fields, checking constants and then checking function bodies. Its registries are keyed by short strings, and its mutable checker state includes the current return type, scope depth, loop count, policy/test flags and a privileged-context flag.

Generic templates, interfaces and impls introduce dependencies that cannot be handled safely by simply adding a substitution call inside the existing per-function loop. The design should specify a deterministic declaration and validation pipeline, and make checker context explicit so an instantiation cannot inherit authority or state from the call site that triggered it.

### 32.1 Required whole-closure phase order

For one root compilation closure, use an explicit pipeline along these lines:

1. Canonicalise and register source modules; retain the import graph and root-closure membership.
2. Collect all top-level declarations and assign stable-in-closure declaration identities before resolving references. Detect duplicate declarations by resolved identity/scope, not accidental short-name map overwrite.
3. Register generic binders and assign each a unique `TypeVarId`; validate duplicate parameters, arity, binder scope and supported declaration forms.
4. Resolve all declaration signatures, field and enum payload types, interface bounds, protected policy references and impl heads to canonical identities. Forward references must not depend on source/import order.
5. Validate nominal layouts and declaration-level constraints, including recursive layout and sealed Grant-freedom obligations.
6. Run abstract validation on every generic template in the root closure, including unused templates.
7. Validate concrete impl signatures and whole-closure coherence; determine the visible, unique implementation relation.
8. Check non-generic declarations and discover concrete generic instantiations. Process the instantiation worklist under shared global budgets and deterministic ordering; validate every concrete instantiation and obligation.
9. Complete all diagnostics and acceptance gates before code generation or output publication.

The precise ordering of independent checks can vary, but no phase may consume unresolved short-name references, and no concrete instantiation may be emitted before all root-closure declaration, template, coherence and security checks have completed.

### 32.2 Isolate checker state and authority

Abstract and concrete generic checking must run in a fresh, explicit function-checking context derived from the declaration and substitution, not by recursively reusing whichever mutable checker state happened to be active at the call site.

At minimum, establish and restore independently:

- lexical value scopes and declaration/binder environments;
- current return type and callable boundary;
- loop/control-flow depth and definite-return state;
- test and policy contexts;
- protected-function privilege and exact policy identity;
- current module identity and visibility context;
- current substitution environment and interface-bound environment;
- recursion/work-budget accounting and diagnostic instantiation trace.

A generic body must not gain `privileged` access because a privileged caller triggered its instantiation. A closure body is a separate callable boundary. A nested generic call uses only the callee's declared bounds and the concrete types resolved for that call; it does not inherit the caller's unrelated interface bounds or protected authority.

Use structured save/restore or immutable context values. If mutable checker state is retained for performance, every entry/exit path—including diagnostics and budget exhaustion—must restore it. Prefer a bounded instantiation trace over recursive unbounded diagnostic expansion.

### 32.3 Determinism and failure atomicity

- Declaration identity, duplicate detection, overload/lookup results, impl selection, instantiation queue order and diagnostic order must not depend on import or declaration traversal order.
- A failed abstract template check invalidates the root closure even if no call instantiates it.
- A failed concrete instantiation invalidates the root closure even if earlier instantiations succeeded.
- A budget failure is a normal diagnostic, not a partially accepted program or stack/memory exhaustion.
- No generated C or final output file is published until all phases succeed; retain the current whole-program check-before-generate barrier.

### 32.4 Required adversarial tests

- Forward references among generic functions, nominal types and interfaces resolve identically under reversed declaration/import order.
- Duplicate same-scope declarations are diagnosed rather than silently replacing registry entries.
- An unused invalid generic template is rejected.
- A generic function called from a protected function cannot read sensitive fields unless its own declared contract legitimately grants that access; caller privilege never leaks into the template.
- A generic function called from a policy/test context does not inherit policy/test-only operations.
- Nested generic calls receive only their own declared interface bounds; unrelated caller bounds cannot satisfy a callee obligation.
- Errors and budget exhaustion restore checker context; subsequent diagnostics and checks are not contaminated.
- The same invalid closure produces equivalent diagnostics and no C output under import/declaration-order permutations.
- Bootstrap and self-hosted compilers agree on phase ordering, rejection and deterministic diagnostics.

This is a required architecture contract for generic checking; the current checker has no generic template or instantiation context.


## 33. Monomorphised C ABI, symbol identity and specialized layouts

The v0.5 proposal chooses monomorphisation, but the current backend is not yet parameterised by canonical declaration or instantiation identity. In `compiler/codegen.cap`, `ctype(Type)` emits `S_<name>*` and `E_<name>*` for nominal types; `fn_sig(Node)` emits `fn_<source-name>`; struct and enum declarations use the source name directly; and `gen_call` looks up a function by its short source name and emits that same symbol. Generic arguments and module identity are absent from these C names.

This is not a cosmetic issue. Distinct specializations and same-spelled declarations from different modules would collide or share an incorrect C layout unless the backend receives resolved specialization identities.

### 33.1 Canonical specialization identity and C name mangling

Every emitted generic specialization must have a canonical identity containing:

- The resolved generic declaration `DeclId`.
- The complete, ordered vector of fully resolved concrete type arguments.
- The specialization kind (function, struct, enum, or other emitted entity).
- Any additional ABI-relevant configuration that can change emitted representation. Do not include irrelevant call-site or source-order data.

Derive C identifiers from that identity using a deterministic, collision-resistant encoding. Do not concatenate unescaped source names or use diagnostic `type_str` output as a symbol key. The encoding must distinguish module-qualified declarations and every distinct argument vector, be independent of import/declaration order, and remain within compiler/backend identifier and generated-file resource limits. If names are shortened or hashed, maintain collision detection against the full canonical identity and fail closed on collision; do not silently alias symbols.

Non-generic declarations must also use resolved declaration identity once modules permit same-spelled declarations. Generated helper symbols, policy IDs, enum tags/constructors and lifted methods must follow the same identity discipline.

### 33.2 Specialize every layout and operation consistently

A concrete `Box<int>` and `Box<string>` are distinct nominal instantiations with independently substituted field layouts. The specialization pass must produce one canonical concrete representation consumed consistently by:

- C forward declarations and struct/enum definitions;
- `ctype` and all parameter, return, local, field and payload declarations;
- `new` allocation and field initialisation;
- field lookup and assignment;
- enum constructors, payload access and pattern matching;
- list/map storage conversions and typed retrieval;
- equality and protected-grant value comparisons;
- function signatures, direct calls, method calls and lifted struct methods;
- constants, global roots and generated initialisation;
- range-analysis facts and any type-keyed checker/codegen cache.

No backend path may fall back to the unspecialized template's source name or original field type after a concrete instantiation has been selected. In particular, enum payload code must use the specialized variant payload types, not read the generic template's unsubstituted field nodes.

### 33.3 GC layout and pointer tracing contract

For each specialized aggregate, establish the runtime allocation/scanning contract. If the collector uses conservative scanning, document and test the assumptions for every concrete field representation. If it uses descriptors or pointer maps, generate a descriptor for each specialization. Pointer-bearing fields must remain traceable; pointer-free specializations must not be accidentally classified as pointer-bearing or secret-wiping solely because of their source generic declaration.

A generic aggregate that is pointer-free for one instantiation and pointer-bearing for another must be represented safely in both cases. A `Box<int>` layout must not be reused as the layout for `Box<Secret>`, `Box<CapStr*>` or another pointer-bearing instantiation. Generic enum payload unions/structs must preserve reachability for every active variant, including nested collections and closure environments. The same specialized layout metadata must be used by allocation, tracing and any secret-aware reclamation path.

Do not infer that conservative scanning or precise descriptors are safe without checking the actual runtime implementation and its tests. The design must name the chosen strategy and its limitations.

### 33.4 Specialization must not mutate templates

The backend should consume immutable or independently owned specialized declarations. Rewriting shared AST nodes in place for one instantiation can corrupt later instantiations, diagnostics, range facts or bootstrap behaviour. Cache specialized representations by canonical specialization identity; keep source provenance mapped to the original template and instantiation trace.

Enforce global limits on generated specializations, aggregate layout nodes, emitted C bytes and mangled identifier length. Resource exhaustion must diagnose before publishing generated output.

### 33.5 Required adversarial tests

- `Box<int>` and `Box<string>` produce distinct C types with the correct substituted fields.
- Two modules' same-spelled `Box<int>` declarations produce distinct C types and function symbols.
- Two instantiations with structurally identical arguments share exactly one specialization; distinct arguments never alias.
- Nested generic structs/enums and mutually recursive nominal layouts produce valid forward declarations and definitions without infinite expansion.
- Generic enum constructors, match payload bindings and payload equality use the selected concrete payload types.
- A generic function called at multiple type arguments has distinct correct signatures and bodies; direct calls resolve to the matching symbol.
- Lifted methods on generic structs receive the correct specialized receiver and method symbol.
- Pointer-free and pointer-bearing instantiations both remain GC-safe; nested references survive collection; secret payload reclamation follows the existing secret-aware policy.
- Mangling is deterministic across import/declaration order and rejects forced hash/name collisions.
- Generated identifiers and output sizes respect explicit limits; exhaustion leaves no partial C output.
- GCC and Clang compile all specialization fixtures at `-O0`, `-O2` and `-O3`; bootstrap and self-hosted output agree.

This section defines required backend work; it does not assert that the current code generator supports generics or that the runtime's generic-layout behaviour has been verified.
true


## 34. Explicit generic syntax-tree representation

The current `Node` AST uses a small set of declaration kinds and generic `s`, `s2`, `n`, `kids` fields; `Type` stores a kind, string name and nested arguments. The parser has no explicit generic-parameter, interface or impl nodes. v0.5 must not encode new semantic constructs through overloaded flags or conventions that require reparsing source text.

Require explicit AST forms for:
- Generic parameter binders, ordered bounds and source spans.
- Generic type/function declarations and type references.
- Interface declarations and required method signatures.
- Impl heads, target types and implementation methods.
- Explicit generic call arguments, kept separate from value arguments.
- Result propagation as a dedicated expression node.
- Function types and closure/capture metadata when implemented.

Parsing requirements:
- Separate grammar productions for binder lists, type arguments, interface/impl declarations and explicit generic call arguments.
- Prefer unambiguous turbofish call syntax (e.g. `identity::<int>(7)`) unless another form is fully specified against comparisons and shifts.
- Define nested `>>` handling without globally splitting shift tokens in expression context.
- Define trailing commas, empty lists, duplicate binders, malformed bounds and wrong arity.
- Error recovery after malformed generic syntax must preserve the following top-level declaration.
- Preserve file/line/column provenance for every binder, bound and type argument, including imported files and lifted methods.

Before semantic analysis, AST invariants must guarantee unique binders per scope, ordered argument lists, distinct unresolved type-variable references (not nominal names), explicit interface/impl node kinds, and no semantic consumption of malformed partial nodes.

Tests must cover documented syntax and expected AST shape; nested generic closers versus shifts/comparisons; malformed syntax and recovery; source locations; parser depth/work limits; fuzzing; and bootstrap/self-hosted parser agreement. This is a prerequisite, not a claim that current Capstan supports these constructs.


## 35. Runtime allocation kinds, specialised layouts and secret reclamation

The current collector is a non-moving conservative mark/sweep collector in `runtime/capstan_gc.h`. Its allocation contract is three-way: kind 0 may contain pointers and is scanned; kind 1 is pointer-free and is not scanned; kind 2 is pointer-free secret storage and is not scanned, then wiped when reclaimed. This is an allocation property, not a C type-name or source-level generic property.

Small allocations (up to 2 KiB) are page/size-class managed. Large allocations are individually allocated and tracked in sorted metadata. Both paths preserve the allocation kind. On small-object sweep, kind-2 slots are zeroed before their first word is reused for the free-list link. The secret environment value is represented as a `CapStr`; its length header occupies that first word and its payload begins after it. The existing unit test correctly checks the payload, not the overwritten allocator header. Large kind-2 objects are volatile-zeroed in full before `free`.

Required v0.5 invariants:

- Every concrete specialised layout must select a compatible allocation kind. Any layout that can contain a managed pointer must use kind 0; it must never be allocated as kind 1 or 2. Pointer-free data may use kind 1. Secret payloads must use kind 2 and must remain pointer-free.
- A closure environment containing a `Secret` reference is a kind-0 traced object; the secret payload remains a separate kind-2 object. Do not mark the whole environment secret merely because it contains a secret reference.
- Specialisation must not infer pointer-freedom from source-level generic syntax, field names, or a partial scan. The fully substituted field/payload layout must determine the allocation contract. Unknown or opaque layouts fail closed.
- Keep tracing and wiping orthogonal: kind 0 is scanned; kind 1 is not; kind 2 is not and is wiped on reclamation. A pointer-bearing object must never be placed in kind 2, since it would not be traced.
- Preserve this contract for structs, enums, collection backing storage, closure environments, nested captures and any future task/async frames. Tests must include one generic template instantiated with both pointer-free and pointer-bearing arguments.

Current evidence and remaining gap:

- `runtime/capstan_gc.h` implements the three allocation kinds, conservative stack/register/global-root scanning, small-page sweeping and a distinct large-object sweep. `runtime/capstan_rt.h` routes `cap_alloc`, `cap_alloc_atomic` and `cap_alloc_secret` to kinds 0, 1 and 2 respectively.
- `tests/unit/test_runtime.c:test_secret_wipe` creates 200 short environment secrets and checks their payload bytes after collection. This exercises the small-object path only; it does not establish the large kind-2 reclamation path.
- Add a large-secret regression that verifies the wipe occurs before the large block is released (for example, through a test-only reclamation observer or allocator hook). Do not make the test read memory after `free`, which would itself be undefined behaviour. Retain the small-object payload test and include boundary sizes around the 2 KiB small/large threshold.
- Test closure/environment reachability separately from payload erasure: a live traced environment must retain its secret payload, and after the environment and all other roots disappear the payload must be wiped on reclamation. Account for conservative false retention; do not promise deterministic lexical-scope erasure.
- These are acceptance criteria and a description of the current collector, not a claim that generic specialisation or closure support is implemented.


### 35.1 Coordination with the active runtime hardening branch

The runtime workstream's PR [#51](https://github.com/DavidFernee/Capstan/pull/51) now addresses the allocator-level concern directly: secret pages keep free-slot indices out of line (so reclaimed secret slots remain wholly zero), and large secret allocations use page-rounded anonymous mappings that are wiped before unmapping. Its branch adds tests for secret-page free-slot uniqueness/zeroing and large-secret mapping reclamation.

This changes the status of the earlier evidence gap: large-secret reclamation is now under active test, but the latest reported Ubuntu/Clang ASan+UBSan run still fails `test_gc_large_secret_mapping()` because the dropped mapping remains marked/reachable in the conservative collector. The runtime workstream has correctly retained the strict assertion and added diagnostics rather than relaxing it. The test currently attempts to demonstrate mapping reclamation and then checks a newly allocated anonymous mapping is zero; the latter is guaranteed by fresh anonymous-mapping semantics and does not prove that the prior mapping was wiped before unmapping. A test-only pre-unmap wipe observer (or equivalent allocator hook) is still needed to prove the wipe itself independently of successful unmapping.

The type-system/backend requirement remains unchanged: monomorphised layouts must select kind 0/1/2 correctly after substitution, and a closure environment that holds a Secret pointer remains kind 0. This section is assurance guidance only; PR #51 owns the runtime implementation and its tests.


### 35.2 Current code-generation allocation defaults

The current `compiler/codegen.cap` confirms that `N_NEW` struct construction and `N_ENUMVAL` enum construction both call `cap_alloc`, i.e. kind 0. This is conservative and safe for mixed layouts because every word is scanned; it may retain objects when scalar words happen to resemble heap addresses, but it does not omit managed references. The runtime's list/map helpers similarly distinguish pointer-bearing storage from pointer-free buffers: ordinary list backing and map keys/values use kind 0, while string/boxed-integer/index buffers and packed bool storage use pointer-free allocation where appropriate.

For the first generic implementation, retaining kind 0 for all user-defined struct/enum specialisations is a defensible correctness-first default. Any later optimisation to kind 1 must be driven by a complete, substituted layout proof and tested against nested pointers, optionals, enum payloads and recursive nominal types. Kind 2 is not a general-purpose "contains Secret" marker: a struct/enum/closure that stores a Secret reference is still pointer-bearing kind 0; only the separate secret payload allocation is kind 2. This is particularly important because the current collector has no per-field pointer bitmap or type descriptor.


## 36. Type-erased collection storage and generic GC safety

The current collection ABI is not a per-element typed layout. `CapList` stores a `CapVal` union (`int64_t` or `void *`) in a backing array; both the list header and backing array are allocated with kind 0. `CapMap` stores `CapStr *` keys and `CapVal` values in kind-0 arrays; its integer index table is kind 1. These traced arrays are deliberately conservative: integer words may resemble heap addresses and cause false retention, but pointer-bearing values are not missed. Do not change these arrays to kind 1 merely because one observed instantiation contains integers.

The existing specialised representations must be preserved explicitly:

- `List<bool>` uses `CapBList`: the header is kind 0 and the packed `bool` backing buffer is kind 1.
- `List<int>` uses `CapList` with pointer-free kind-1 backing storage (`cap_ilist_push`); the header remains traced. The representation is selected after monomorphisation (#1061).
- In generated C, `int?` and `bool?` are `CapOptI` values (an integer and a presence flag), not kind-1 heap boxes. Some runtime helpers still return boxed values, immediately converted by `cap_opt_unbox`. Native scalar optionals are unboxed in locals and struct fields only; its parameters, results and payloads retain the boxed ABI (#1061). These scalar representations do not license pointer-free storage of other erased elements.

Other non-scalar values are stored as pointers in `CapVal`, including strings, structs, enums, collections, optional non-scalars and Secret payloads. The container arrays must therefore remain kind 0. A Secret stored in a list/map is a pointer to its separate kind-2 payload; the list/map header and backing arrays are not secret allocations. Map keys are always `CapStr *`; the map index array is pointer-free kind 1. `cap_list_sort_i` uses a kind-1 temporary because it sorts integer values; `cap_list_sort_s` uses kind 0 because its temporary contains string pointers.

Required generic implementation invariants:

- Monomorphisation must preserve the existing erased ABI unless an explicit new representation is designed. For each specialised collection, the runtime representation, element boxing/unboxing and allocation kinds must agree.
- Never allocate a `CapVal` array, map key/value array, or any pointer-bearing sort/copy temporary as kind 1. A pointer-free temporary may use kind 1 only when its operation is proven not to hold managed references.
- The packed list paths are selected only for exactly `bool` or `int` after substitution, not an optional or an unconstrained type variable. Preserve the erased ABI for pointer-bearing values; any scalar-optional collection representation must agree with its value/presence layout and the collector contract.
- Keep Grant non-escape checks independent of GC reachability: tracing a Grant safely does not make storing it legal.
- Add GC-stress tests for list/map growth, replacement, removal, sorting and nested values for `int`, `bool`, `string`, struct, enum, optional scalar, optional pointer and Secret specialisations. Include a Secret payload retained through a live collection, then reclaimed after all collection roots disappear.
- For existing or future kind-1 scalar backing stores, test that the selected layout is derived from the fully substituted type and cannot be confused by qualifiers, optionals, aliases, enums or module-local nominal types.

Current evidence: `compiler/codegen.cap` uses `cap_vi`/`cap_vp` and `from_val` to encode/decode list and map elements; `runtime/capstan_rt.h` implements the allocation choices above. Existing unit tests cover ordinary collection operations and map growth, but do not constitute the generic-specialisation/GC-stress matrix required here. This section records the integrated packed scalar representations and specifies further acceptance criteria; it does not claim the full generic-specialisation/GC-stress matrix is complete.


## 37. Specialised global roots and GC-visible storage

The current code generator emits a global root registration for each non-scalar constant before assigning its value in `cap_init_globals`. The runtime stores the address of that global in its explicit root table and visits each registered slot during collection. Scalar `int`/`bool` constants are omitted; optional scalar values are represented by pointers to atomic boxes and therefore are non-scalar for root registration. The collector separately scans the active stack and saved register state conservatively.

Generic support must preserve this distinction after full type substitution:

- A specialised global whose C representation can hold a managed pointer must be registered as a root before its initialiser can allocate or trigger collection. This includes structs, enums (including generic `Result`), strings and qualifiers, collections, closures, optional non-scalar values, and boxed optional scalars.
- Only representations proven to contain no managed pointer may omit root registration. Do not use source-level generic syntax or a pre-substitution type-variable classification to decide.
- Root registration must use the address of the actual global pointer slot, not the pointed-to object or a temporary. Initialise/register ordering must ensure no allocation can occur while a heap pointer is stored only in an unregistered global.
- If generic constants or generated static caches are added, include them in the same root audit. A monomorphised function's local pointer values rely on the collector's conservative stack/register scan; closure environments and other heap aggregates rely on kind-0 tracing.
- Test global roots under forced collection during initialisation, including generic struct/enum/Result values, nested collections, optional scalar boxes, and Secret references. Verify that a rooted aggregate retains all transitively reachable objects and that removing the global root permits eventual reclamation (allowing conservative false retention).

Current evidence: `compiler/codegen.cap` calls `cap_gc_root((void **)&g_<name>)` for non-scalar constants before emitting the initialiser assignment; `runtime/capstan_gc.h` traverses the registered root slots on every collection. The new generic root cases are acceptance criteria, not existing generic functionality.


## 38. Clear vacated pointer slots in traced collection backing storage

The collector scans the full allocated size of kind-0 objects, not the logical `CapList.len` or `CapMap.len`. The current collection operations reduce logical length without consistently clearing the vacated backing slots:

- `cap_list_pop_p` decrements `len` but leaves the old `CapVal.p` in the slot.
- `cap_list_clear` sets `len = 0` without clearing any elements.
- `cap_list_remove` shifts elements left and decrements `len`, leaving a duplicate of the former last element in the now-unused final slot.
- `cap_map_remove` shifts keys and values left and decrements `len`, leaving the former final key/value in unused capacity.

Because the list/map backing arrays are kind 0, those stale pointer-shaped words remain collector roots for as long as the collection and its backing arrays remain live. A Secret removed from a still-live collection can therefore remain reachable and unwiped; this is not a collector false positive but a stale reference retained in the collection's allocated storage. The same issue unnecessarily retains ordinary objects and can amplify memory pressure.

Required runtime correction and regression coverage:

- After preserving any value being returned, clear the vacated `CapVal` slot in pointer-valued list pop/remove operations. After shifting during remove, clear the final now-unused slot.
- `cap_list_clear` must clear the formerly live element range before or as it resets the logical length. Do not clear a slot before a returned value has been copied out.
- After `cap_map_remove` shifts entries, clear both the final unused key slot and value slot before any subsequent allocation/collection.
- Keep `cap_list_pop_peek_i` semantics intact: it returns a pointer to an integer slot for immediate unboxed inspection, not a managed object reference. Do not invalidate that slot before the caller reads it.
- Add direct unit assertions that vacated slots are zero/null after pop, clear, remove and map remove, plus GC-stress tests showing a Secret held only in a removed/cleared entry becomes eligible for reclamation once the returned value and all other roots are gone. Account for conservative stack/register false retention in the reclamation test.
- Apply the same rule to future generic collection representations and any pointer-bearing buffer whose logical length can shrink.

This is a current runtime finding, not merely a generic-feature acceptance criterion. PR #51's current branch has the same operations and should address it there; this type-system assurance branch records the dependency and does not modify runtime code.


### 38.1. Scalar pop paths and immediate unboxed reads

The vacated-slot audit also includes scalar values stored in the pointer-bearing `CapVal` array. `cap_list_pop_i` copies the integer into a newly allocated optional box, but leaves the original integer bits in the old slot. Because the backing allocation is kind 0 and fully scanned, an integer bit pattern that resembles a heap address can cause conservative false retention. The runtime contributor has acknowledged this path and should clear the slot after copying the scalar, before any allocation that can collect (or otherwise prove the copied value is safely rooted across that allocation).

`cap_list_pop_peek_i` is different: it returns a pointer into the vacated slot for immediate unboxed inspection by generated `if (let ...)` code. Clearing the slot inside that helper would invalidate the returned pointer. Preserve its immediate-read contract; if the implementation later wants to clear the slot, change the compiler/runtime protocol together so the scalar is copied before clearing. Do not apply this rule to `CapBList`'s atomic bool buffer as though it contained managed pointers; its stale bytes cannot retain managed objects.

Add direct tests for `cap_list_pop_i` slot clearing and generated immediate-peek correctness, alongside the pointer-slot tests above.

## 39. Allocation safepoints, temporary buffers and root preservation

The current runtime's allocation path may collect before satisfying an allocation request. The collector scans the active stack, a `setjmp` register spill, registered global roots, and transitively scanned kind-0 objects. This is the current conservative-root contract; it is not a precise per-local root map.

The collection helpers inspected for this review retain their live inputs across their allocation calls under the current C calling convention and conservative stack/register scan:

- `cap_list_push`: the list and incoming `CapVal` remain live while a replacement backing array is allocated; the old list remains reachable until the replacement is installed.
- `cap_map_set`: the map, incoming key/value and newly allocated key/value buffers remain live while the second buffer is allocated; after installation, the map traces the new buffers.
- `cap_map_reindex`: keys remain reachable through the map's kind-0 key array while the pointer-free index table is allocated and rebuilt.
- `cap_list_sort_s`: the temporary merge-sort buffer is kind 0 because it contains string pointers; `cap_list_sort_i` uses kind 1 because it contains only integers.
- `cap_join`: its input list and separator remain live while the pointer-free result string is allocated; the result itself contains bytes, not managed references.

No missing-root defect was established in these paths by source inspection. This conclusion depends on the existing conservative stack/register scanning contract and must be revisited if generated code moves to precise roots, if the runtime gains moving collection, or if allocation helpers become asynchronous/re-entrant.

Generic/backend acceptance criteria:

- Every allocation-capable helper must document which managed references remain live across its safepoints and how they are rooted.
- New specialised buffers must select allocation kind from the fully resolved layout; pointer-bearing temporaries are kind 0, and kind 1 requires proof that no managed pointer can be stored.
- During grow/copy/swap, at least one traced owner must retain each live managed value until the replacement is installed; incoming values must remain roots until copied into traced storage.
- Temporary buffers containing managed pointers must themselves be traced while live. Temporary scalar/index/byte buffers may be atomic only when no managed pointer can enter them.
- Add GC-stress tests that force collection at each allocation in list growth, map growth/reindex, pointer-bearing sorting and nested aggregate insertion. Assert value integrity and reachability, then test eventual reclamation after all roots and stale slots are cleared.
- Treat conservative false retention as possible: tests must not assume immediate reclamation merely because a source-level variable or collection entry is dead. Direct vacated-slot assertions should separately prove that the runtime has removed its own stale references.

This section records a source-level audit and future acceptance criteria; it does not claim a formal proof of C compiler register behaviour or add precise root tracking.


## 40. Generated expression temporaries and global-root initialisation

The current C backend documents Capstan's left-to-right evaluation guarantee and uses statement-expression temporaries to sequence multiple non-simple operands. This is important for allocation safepoints: a managed value evaluated before a later operand allocates must remain live while that allocation may collect.

Current code-generation observations:

- `operands` generates child expressions in AST order; `hoist` materialises non-simple operands in that order when more than one operand is non-simple.
- List/map operations, indexing and ordinary calls use this operand machinery. Generated receiver/value temporaries therefore need to remain ordinary C locals visible to the current conservative stack/register scanner.
- Struct and enum construction allocate the aggregate before evaluating and assigning payload/field initialisers. The construction pointer remains in a generated C local while later initialisers execute; already assigned pointer-bearing fields are visible through the traced aggregate.
- `cap_init_globals` registers each non-scalar global address with `cap_gc_root` before evaluating and assigning that global's initializer. Optional scalar values are pointer-bearing and must be included. Later globals remain zero-initialised until their own registration/initialisation.
- The current backend does not emit precise per-local root maps. Its correctness relies on the runtime's conservative stack/register scan and traced aggregate layouts.

Acceptance criteria for generic code generation:

1. Preserve the evaluation order of all source operands, including interactions between a simple variable read and a later side-effecting expression. Do not assume that C's argument evaluation order is left-to-right.
2. Any managed value held across an allocation-capable expression must remain visible to the collector under the documented root strategy. If generated C changes to heap frames, coroutine state, tail-call elimination, or precise roots, revisit this contract explicitly.
3. Register each pointer-bearing global slot before evaluating an initializer that may allocate. Specialised constants, optional scalar boxes, generic enums/Result values, closures and nested collections must use their resolved pointer-bearing representation when deciding root registration.
4. Keep partially constructed aggregates reachable across allocating field/payload initialisers. Do not publish an aggregate as complete until all required initialisation and validation has succeeded.
5. Add stress tests for nested allocating expressions in call arguments, list/map insertion, struct fields, enum payloads and global initialisers. Check source-order side effects and that earlier managed values survive later allocations.
6. Test global initialisers that allocate repeatedly with collection-on-every-allocation, including optional scalar and pointer-bearing aggregate constants.

One sequencing limitation deserves separate attention: the current `hoist` helper only materialises operands when more than one is classified non-simple. That is sufficient to order multiple effectful expressions, but it is not a general proof of left-to-right observation when a simple variable read is paired with a later expression that can mutate the variable through an alias. The language's aliasing/mutation rules and the compiler's definition of a simple operand must jointly justify that optimisation; otherwise hoist all operands from the first potentially effectful operand onward. This is a sequencing audit item, not an established GC-root defect.

This section records source inspection and acceptance criteria; no compiler change or test run is claimed.
