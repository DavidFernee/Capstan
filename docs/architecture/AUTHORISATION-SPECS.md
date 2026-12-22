# Authorisation specifications: closing CWE-863

> Status: design for #861 item 3 (CWE-863, incorrect authorisation), decided by David on
> 8 December 2026 (§7). Nothing here is implemented yet. It builds on R1 to R3 and D1 (PROTECTED-BY-DEFAULT.md), which close
> CWE-862 (*missing* authorisation).

## 1. The gap

After R2, R3 and D1, every effect and every protected read behind an entry point needs a grant,
and a grant comes only from a policy. What nothing checks is that the policy is the *right* one.
CWE-863 is a check that exists but is wrong:

- a route that edits a document uses `CanView` instead of `CanEdit`;
- a policy compares `u.id == d.owner` but forgets the tenant (`u.org == d.org`), so one
  customer's administrator can act on another's records;
- an "or" where an "and" was meant: `u.role == Role.Admin || u.org == d.org`;
- a later change widens a policy that other routes relied on.

Each of these is a policy that compiles, is called, and grants. The compiler can't know the
intent unless the program states it. So the program states it once, per kind of data and per
action, in a form short enough to review, and the compiler proves that every policy guarding
that action on that data implies it. What remains is a wrong statement of intent: a
requirements error, which the claim names (#861, "relative to a stated specification").

## 2. Access specifications

A sensitive struct declares who may do what to it:

```capstan
sensitive struct Doc {
    int id;
    int owner;
    int org;
    Map<bool> editors;          // keyed by user name
    string body;
}

access Doc (User u, Doc d) {
    read:   u.org == d.org && (u.id == d.owner || u.role == Role.Admin || d.editors.has(u.name));
    write:  u.org == d.org && (u.id == d.owner || d.editors.has(u.name));
    delete: u.org == d.org && u.id == d.owner;
}
```

- **Actions.** Every `access` block has exactly three: `read`, `write` and `delete`. An action
  that nobody may perform is written `false`, so a missing action can't be mistaken for a
  permitted one.
- **Mandatory.** Every sensitive struct reachable from an entry point other than `main` has an
  `access` block. Under R3 that includes every non-public struct behind such an entry point.
  A missing block is a compile error.
- **A small logic.** The language of the conditions is deliberately small, so that implication
  between two conditions is decidable and has short counterexamples:
  - `&&`, `||` and `!`;
  - `==` and `!=` on ints, bools, strings and enum variants;
  - `<`, `<=`, `>` and `>=` on ints;
  - field paths from the parameters;
  - `.has(x)` on a `Map` field (Capstan's membership test);
  - constants;
  - no calls, loops or arithmetic beyond `+` and `-` with a constant.
- **Each condition can refuse** (David's decision of 10 December 2026; CWE-863, in every
  build). A condition that grants every request (`true`, `w.name == w.name`, `x == y || x != y`)
  is refused; a struct anyone may read, write or delete is not sensitive, so `true` has no
  meaning of its own here. Because a block has no tests, the compiler finds the witness itself:
  it evaluates the condition on symbolic arguments for every outcome of its comparisons, and for
  an outcome that refuses constructs a request with those outcomes and evaluates the condition on
  it concretely. A condition with no request it is seen to refuse is refused too (docs/SPEC.md,
  "Policy analysis").

## 3. What the compiler proves

### 3.1 Every effect names its action

The checker already knows, for every protected function, which sensitive structs it reads and
writes (R3 needs this to require the grant). It now classifies each access to a value of a
sensitive struct `S` that is bound to a policy role:

- reading a field is `read` on `S`;
- assigning a field, or passing the value to a function that does, is `write` on `S`;
- removing it from the collection that holds it (`remove`, `remove_at`, `delete` on a store), or
  calling a function marked `deletes S`, is `delete` on `S`.

### 3.2 Every guarding policy implies the specification

For a protected function guarded by policy `P`, and each action `a` it performs on a sensitive
struct `S` in role `r` of `P`, the compiler proves:

> for all values of `P`'s parameters: `P(params)` implies `access S.a`, with `access S`'s
> parameters bound to `P`'s by role and type.

The proof works on the policy's body. Policies that guard an effect on a sensitive struct must
stay in a **decidable fragment**: straight-line conditions over the same small logic, early
`return`s, `if`s, and calls to other policies in the fragment. A policy outside it can still
guard non-sensitive effects (R2) but not reads or writes of a sensitive struct.

The implication is checked by a decision procedure for this fragment:
- the propositional part by DPLL;
- equalities by congruence closure;
- integer comparisons by the existing linear-arithmetic procedure (`lib/hol/arith_dp.cap`);
- `has` by treating each membership as an atom.

The procedure runs **inside the HOL kernel** (lib/hol), so every accepted implication is a
theorem, and every refused one comes with a counterexample. The compiler prints the
counterexample as concrete values:

```
error[CWE-863]: policy CanView does not imply access Doc.write, which update_body() needs:
  u = User{id: 7, name: "ana", org: 2, role: Member}, d = Doc{owner: 7, org: 3, editors: {}}
  CanView grants (u.id == d.owner), but access Doc.write requires u.org == d.org
```

### 3.3 Routes

A route's handler is a protected function, so §3.2 covers it. The loader's result is bound to
the policy's parameters by role, so `d` in the specification is the document the route loaded,
not a different one. CWE-639, a grant reused for another object, is already stopped at run time
by grant binding.

## 4. Changes over time

Because the specification is separate from the policies, widening a policy that a route relies
on fails to compile wherever the wider policy no longer implies the specification. Widening the
specification itself is a one-line diff in one place, which review sees. The assurance report
lists every `access` block, with a digest of each, so a change to one is visible in the release
evidence.

## 5. Claim, and what it rests on

**Claim (language layer):** in a program that compiles, every read, write and deletion of a
sensitive struct behind an entry point is guarded by a policy that provably implies that
struct's stated access specification for that action.

It rests on:
- **A1 and A2** (PROTECTED-BY-DEFAULT.md §6): an outside actor reaches the program only through a
  declared entry point, and `main` acts with its user's own authority;
- the **identity** in the policy's `User` value being the authenticated one: Gangway and
  Mainmast supply it (the identity half of 306);
- the **specification** saying what the organisation means. That is a requirements question,
  named in the claim, not hidden in a footnote.

Not claimed: that the specification is wise, or that data placed in a public struct should not
have been.

## 6. Stages

1. `access` blocks: the syntax, the small logic and the mandatory rule. Reject tests for a
   missing block and for each construct outside the logic.
2. Effect classification (§3.1), reusing R3's analysis, with tests for each kind of access and
   through calls.
3. The decidable-fragment check for policies, and the implication procedure, first as checked
   code in the compiler, with counterexamples, and with differential tests against brute-force
   enumeration over small domains.
4. The same procedure in the HOL kernel, producing a theorem per obligation, with the compiler's
   verdict required to agree.
5. Atlas: CWE-863 moves from "assumed" to "prevented relative to the stated specification", with
   attempts for each bug in §1.

## 7. Decisions (David, 8 December 2026)

1. **Three fixed actions:** `read`, `write` and `delete`. Named actions (`approve`, `publish`)
   may come later, each attached to the functions marked with it.
2. **Mandatory:** every sensitive struct reachable from an entry point other than `main` has an
   `access` block; a missing one is a compile error.
3. **The decidable fragment:** a policy that guards reads, writes or deletions of a sensitive
   struct must stay in the fragment of §3.2. Logic that needs loops or arbitrary calls moves into
   the identity provider, or into a field computed when the data is stored.
