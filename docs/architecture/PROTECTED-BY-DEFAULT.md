# Design note: protected by default at the boundary (CWE-862, CWE-306)

- **Status:** proposed for David's review, 6 December 2026. Design only: this note adds no code.
- **Author:** Claude (native-path lead session).
- **Requested by:** David (6 December 2026: prevent 19 of the 2025 CWE Top 25 before April 2027).
- **Related:** #861 (Top 25 standing); `docs/CWE-TOP25-ASSURANCE-PLAN.md` (rows 862 and 306);
  `docs/SPEC.md` (policies, grants, `protected`, `sensitive struct`, routes);
  `AUTH-FORMS-RFC.md` §3b rule C1 (a route needs a `protected(P)` handler or a `Public` policy);
  `CLASSIFICATION-RFC.md` §5 (data labelled by its source).

## 1. The two gaps

The atlas (`tests/cwe/atlas.py`) records two programs that still compile:

| CWE | Attempt | Why it compiles today |
| --- | --- | --- |
| 862, missing authorisation | `struct Record { … }` and `string read_any(Record r) { return r.body; }` | Fields need a grant only when the type is declared `sensitive`. Forgetting the declaration leaves every path open. |
| 306, missing authentication for a critical function | `void delete_all_records() { }` | Nothing marks an operation as critical unless it touches sensitive data, so it must be declared `protected`, and can be forgotten. |

Both gaps share a cause. Protection is **opt-in**: the programmer has to remember to say what needs
it. The fix is to make protection the default and the exemption explicit, in the places where it
matters.

## 2. Where it matters: the boundary

Both weaknesses are about an actor reaching data or an operation without authority. In a Capstan
program, an actor can get in in only two ways:

1. **`main`**, run by a local user. The operating system has already authenticated that user, and
   the program acts with the user's own authority. A tool that reads its user's files or deletes
   its user's records is not missing an authorisation check. (This is assumption A1, §6.)
2. **An entry point another actor can invoke.** Today that is a `route`. Later it will include
   Topsail's API endpoints, Gangway's form handlers, and any listener or IPC handler.

Capstan has no raw socket or listener API. A remote actor can reach a program only through a
declared entry point (assumption A2). So "protected by default" can be scoped to code reachable
from entry points. That keeps the rule exact where the threat is, and leaves alone the compiler,
Shroud, Seachest and every command-line tool, which have no entry points.

## 3. Proposal

### R1. Every entry point declares its authentication

Routes already do this: the handler is `protected(P)`, or the route is `public` with a
`public policy` (SPEC, routes; AUTH-FORMS C1). R1 makes it a language invariant rather than a
property of one facility:

- Every entry-point form the language adds (endpoint, form handler, listener, IPC handler) must name
  a policy or say `public`. An unguarded entry point does not compile.
- `public` on an entry point is a recorded decision. The build's assurance report lists every
  public entry point, as it lists every `trust()`.

### R2. Critical effects need a grant behind a public entry point

A **critical effect** is a builtin that changes state outside the program:

- `write_file` and its typed variants;
- `run`;
- `sql_query`;
- storage writes, such as Bosun's Locker when it lands. (Workspace access is read-only today.)

The list is a table in the checker, and every new state-changing builtin must be classified.

Code reachable from a `public` entry point may perform a critical effect only inside a
`protected` function, so only with a grant. The checker already follows calls for lock order
(`lo_summaries`, CWE-833). R2 uses the same call-following summaries. Code reached from a
protected handler already holds a grant, so R2 adds nothing there. Code reached only from `main`
or a test is not affected.

R1 and R2 close CWE-306. An unauthenticated actor can reach only `public` entry points, and from
there no critical effect happens without a grant.

### R3. Data is protected by default behind an entry point

In code reachable from any entry point other than `main` or a test, a struct's fields can be read
or changed only under a grant, exactly as for a `sensitive struct` today, unless the struct is
declared **`public struct`**. `sensitive struct` keeps its meaning everywhere, including in `main`.

- `public struct` is the recorded decision that a type's contents may be served without
  authorisation (a page title, a product listing). The assurance report lists every one.
- When data labels land (CLASSIFICATION-RFC §5), a `public struct` cannot hold a value from a
  labelled source: the label wins, and declaring it public is a compile error. Labelled data then
  has no opt-out at all.

R3 closes CWE-862 for every type an outside actor can reach. The only way through is a declared
`public struct`, which the report lists and which labelled data cannot use.

### What does not change

- Programs without entry points: no change at all.
- Protected handlers: already hold a grant, so no change.
- Existing `sensitive struct`, policy and grant rules: unchanged. R3 extends their reach; it does
  not alter them.

## 4. The atlas after this

| CWE | New standing | New attempts (each must be refused) |
| --- | --- | --- |
| 306 | Prevented, under A1 and A2 | A public route whose handler deletes records (`write_file`) directly; the same through two helper calls; an unguarded entry point |
| 862 | Prevented for types an outside actor can reach; the only exemption is a declared `public struct` | A public route returning a field of an undeclared `Record`; the same through a helper; a labelled value stored in a `public struct` (once labels land) |

The current gap attempts are kept and reclassified with a note. They run from `main`, so they are
the local user acting on their own data (A1).

Counting. **306 moves to prevented.** 862 is prevented in every attempt, but a reviewer may fairly
count it with CWE-22, as "prevented except through a recorded exemption", because `public struct`
is a programmer's declaration. That gives either **19 prevented**, or **18 prevented and 2 through
an audited exemption**. The paper should state which counting it uses. I'd count 862 with 22 to be
safe, unless labels have landed by April. With labels, labelled data has no exemption at all.

The claims for 284 and 639 widen with 862, from "declared sensitive types" to "types reachable
from an entry point".

## 5. Work

1. **Checker:** an entry-point table, built from routes now and extended as each new facility
   lands; a reachability pass reusing the call summaries; the critical-effect table; and R2 and R3
   as new diagnostics (CWE-306 and CWE-862).
2. **Spec and RFC text,** through the docs lane: SPEC sections for `public struct`, R1 to R3, and
   the critical-effect table; an amendment noting that AUTH-FORMS C1 becomes R1.
3. **Atlas:** the new attempts in §4, with the existing ones reclassified.
4. **Native backend:** nothing. The rules are checker-only, and both backends share the checker.
5. **Proof:** the predicate for each row of the Top 25 plan is restated over entry points. The
   HOL proof that the checker enforces R2 and R3 is part of the security-guarantee proofs, after
   #871.

Estimate: checker and atlas work about two days; spec text through the docs lane alongside.

## 6. Assumptions

- **A1.** The operating system authenticates the local user who runs `main`. The program acts with
  that user's authority.
- **A2.** Capstan exposes no network listener or IPC endpoint except through a declared entry
  point. Enforced by R1, and by a test that the standard library offers no other listening API.

## 7. Questions for David

1. **The keyword.** Is `public struct` the right name? It matches `public policy` and
   `public route`, which also mark a deliberate absence of protection.
2. **Shroud.** Should Shroud windows count as entry points? A window is driven by the local user,
   so under A1 it is like `main`. A window that shows remote data would still get its data through
   an entry point.
3. **Counting.** Should the paper count 862 as prevented, or with 22?
