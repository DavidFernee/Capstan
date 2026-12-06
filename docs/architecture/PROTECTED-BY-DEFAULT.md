# Design note: protected by default at the boundary (CWE-862, CWE-306)

- **Status:** proposed, 6 December 2026, with David's decisions D1 and D2 (§3a) recorded. Design
  only: this note adds no code.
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
- A `public struct` cannot hold a labelled value: the label wins, and storing one is a compile
  error. Under D1 (§3a) every input is labelled, so a `public struct` can hold only data the
  program itself wrote: literals, constants and values computed from them.

R3 closes CWE-862 for every type an outside actor can reach. A `public struct` cannot carry
outside data, so it is not an exemption from authorisation. The only route from labelled data to
an unauthenticated actor is `declassify`, which itself needs a grant and writes an audit event.

## 3a. Decisions: every input is classified and untrusted (David, 6 December 2026)

| ID | Decision |
| --- | --- |
| D1 | **Every input is classified automatically.** Each input source gives its values a classification label: command-line arguments, standard input, environment variables, files, request bodies and database reads. There is no unlabelled input. |
| D3 | **All input is untrusted.** Every value from outside the program is `Tainted`, whatever its source and however well its sender is authenticated. Authentication gives an actor authority (a grant); it never makes their data trusted. A signed-in user's form field, a verified local keystroke and a file of the program's own classification are all `Tainted` until validated. |
| D4 | **Windows are entry points.** A Shroud window is an entry point (R1). Its default policy is the built-in **session policy**, which holds only for input from the physical seat (keyboard and pointer) of the user who launched the program. Remote display, injected or synthetic input, and input from another user all fail it, so a window driven that way cannot reach a critical effect or protected data unless the program declares its own policy (a kiosk declares a Gangway sign-in policy). Where the compositor cannot vouch for an input's origin, Shroud treats it as failing the session policy. |
| D2 | **In Schooner, every file has a classification, and a file without one cannot exist.** Following the Unix idea that everything is a file, the classification is attached to the file itself (to every file-system object, including devices, pipes and sockets) and set when it is created. Schooner refuses to create an object without one. |

What follows, for Capstan:

- **The default label is the project's own level.** Unless a source declares a level, its values
  take the project classification: OFFICIAL: Sensitive for a new project (CLASSIFICATION-RFC
  CL-D7). If the default were the lowest level, labelling would protect nothing.
- **Sources can be declared higher, never lower.** A value's label can only go down through
  `declassify` (CLASSIFICATION-RFC §5.3).
- **On Schooner, a file read takes the file's own classification** (D2), so a program needs no
  declaration: the label comes from the file system. On other hosts, files take the project's
  level under D1.
- **Values the program writes itself** (literals, constants) are unclassified until combined with
  labelled data. Combining two values takes the higher label.
- **`main`'s own outputs are at the project's level.** The local user running `main` is cleared
  for their own data (A1), so command-line tools, the compiler and existing programs need no
  change. Writing labelled data to a sink below its level is refused (CLASSIFICATION-RFC §5.2).
  That includes, on Schooner, a file whose classification is lower.
- **Implicit flows.** Until research item F1-D04 is done, a write to a lower-level sink inside a
  branch that depends on labelled data is refused (CLASSIFICATION-RFC §5.2's interim rule). That
  is strict but sound.
- **This changes the classification RFC.** §5.1 says undeclared input in a classified project is
  rejected. Under D1 it is labelled at the project's level instead: equally safe, because labels
  only rise. That change goes to the docs lane.

### What does not change

- Programs without entry points: no change at all.
- Protected handlers: already hold a grant, so no change.
- Existing `sensitive struct`, policy and grant rules: unchanged. R3 extends their reach; it does
  not alter them.

## 4. The atlas after this

| CWE | New standing | New attempts (each must be refused) |
| --- | --- | --- |
| 306 | Prevented, under A1 and A2 | A public route whose handler deletes records (`write_file`) directly; the same through two helper calls; an unguarded entry point |
| 862 | Prevented for every type an outside actor can reach | A public route returning a field of an undeclared `Record`; the same through a helper; input stored in a `public struct`; input returned from a public route without `declassify` |

The current gap attempts are kept and reclassified with a note. They run from `main`, so they are
the local user acting on their own data (A1).

Counting. **306 and 862 both move to prevented: 19 of the 2025 Top 25**, plus CWE-22 through the
audited `trust()` escape. 862 counts as prevented only once D1's input labels are enforced. Before
then, `public struct` could hold outside data, so the paper must not claim 862 until the label
checks land.

The claims for 284 and 639 widen with 862, from "declared sensitive types" to "types reachable
from an entry point".

## 5. Work

1. **Checker:** an entry-point table, built from routes now and extended as each new facility
   lands; a reachability pass reusing the call summaries; the critical-effect table; and R2 and R3
   as new diagnostics (CWE-306 and CWE-862).
2. **Input labels (D1):** the label on every input builtin, at the project's level by default;
   label propagation through expressions, calls and struct fields; the no-write-down check at
   sinks; and the interim implicit-flow rule. This is CLASSIFICATION-RFC stage CL2, brought
   forward because 862 depends on it.
3. **Spec and RFC text,** through the docs lane: SPEC sections for `public struct`, R1 to R3,
   input labels and the critical-effect table; an amendment noting that AUTH-FORMS C1 becomes R1;
   the CLASSIFICATION-RFC change above; and D2 for the Schooner design.
4. **Atlas:** the new attempts in §4, with the existing ones reclassified.
5. **Native backend:** nothing. The rules are checker-only, and both backends share the checker.
6. **Untrusted input (D3):** nearly every input builtin already returns `Tainted` (`read_file`,
   `read_line`, `read_bytes`, `workspace_read_file`, `display_receive`, `display_read_fd`, Shroud
   text fields). The exception is `args()`, which returns `List<string>` because the operator
   supplies it. Under D3 it returns `List<Tainted>`. That is a breaking change: the compiler, its
   tools and every command-line program must validate their arguments before use, which the
   migration does mechanically with `validate_path`, `validate_int` and so on, never `trust()`.
   `secret_env` keeps returning `Secret`, which already cannot be used as text.
7. **Shroud (D4):** windows as entry points; the session policy, fed by the host's report of
   each input's origin (a seat device, synthetic, remote); unverifiable origin fails it. Window
   input stays `Tainted` (D3), as text fields already are.
8. **Schooner (D2):** a classification on every file-system object, required when it is created,
   for the Schooner lane. Capstan's file builtins read it there.
9. **Proof:** the predicate for each row of the Top 25 plan is restated over entry points. The
   HOL proof that the checker enforces R2 and R3 is part of the security-guarantee proofs, after
   #871.

Estimate: R1 to R3 and the atlas, about two days; input labels with propagation and the sink
checks, about a week. The spec text goes through the docs lane alongside.

## 6. Assumptions

- **A1.** The operating system authenticates the local user who runs `main`. The program acts with
  that user's authority. A1 is about authority only: `main`'s input is still `Tainted` (D3). It does
  not cover windows (D4).
- **A2.** Capstan exposes no network listener or IPC endpoint except through a declared entry
  point. Enforced by R1, and by a test that the standard library offers no other listening API.

## 7. Questions for David

1. ~~The keyword.~~ Settled (David, 6 December): `public struct`, matching `public policy` and
   `public route`.
2. ~~Shroud.~~ Settled by D4: windows are entry points, with the session policy as the default.
   A1 does not cover them, because remote display, injected input and shared screens all break the
   assumption that the person at the screen launched the program.
3. ~~Counting.~~ Settled by D1: 862 counts as prevented once input labels are enforced.
