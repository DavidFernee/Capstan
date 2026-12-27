# Inheritance v0.1

**Status:** accepted by David, 27 December 2026 (Melbourne), and implemented in `compiler/parser.cap` and
`compiler/checker.cap`. The rules as a programmer meets them are in `docs/SPEC.md`, "Inheritance". Section 11 says what
building it settled or changed.
**Asked for by:** David, 27 December 2026 (Melbourne)
**Amends:** [V0.5 design, section 1](../V0.5-DESIGN.md), which leaves inheritance out and gives no reason
**Judged by:** the principle that vulnerabilities should be inexpressible
([construction-safety contract](../architecture/CONSTRUCTION-SAFETY-CONTRACT.md))
**Repository snapshot:** the experiments in section 9 were run on #1355 at `9b59bbd9`

## 1. Summary

```java
open struct Person { int years; public int tall; int age() { return self.years; } }

struct Athlete extends Person { public int skill; }

int f(Athlete a) { return a.tall + a.age() + a.skill; }     // Person's parts, used as Athlete's own
```

- An `Athlete` **contains a whole `Person`**, and the compiler lets a program use the person's fields
  and methods as if they were the athlete's. Improve `Person`, rebuild, and every child has the
  improvement.
- **Nothing is ever overridden.** A child adds. It never replaces what its parent does.
- **A child does not turn into its parent, nor a parent into its child.** A function that wants a
  `Person` is given the athlete's person, written `a as Person`. Nothing converts the other way.
- It is **rewritten into ordinary Capstan before it is checked**, as generics are. Every existing rule
  about secrets, untrusted text, private fields, locks and actors then applies unchanged.

This is less than Java or C++ calls inheritance. Section 3 says why the missing part, overriding, is
where the vulnerabilities are, and section 7 says what to use in its place.

The examples use the field rule David chose on 27 December 2026: a field is private to its file unless marked
`public`. That is a change of its own (#1434), and this one is built on it.

## 2. The three starting rules, tested

The offer David accepted had three rules. Two do not hold as they were worded.

| Starting rule | Finding | In this design |
|---|---|---|
| Nothing can be overridden unless its author allows it, and a method that does a security check never can be | **The second half cannot be enforced.** The compiler recognises Capstan's own checks (`authorize`, policies, `protected` functions, validators). It cannot recognise one a programmer wrote, such as `bool may_enter()` that compares two numbers: whether a method "is a security check" is a question about what its author meant. | Stronger: no method can be overridden at all, so nothing needs to be recognised. |
| A parent can never be treated as a child | Holds. It is already the rule for every struct: types are equal or they do not fit. | Kept, with no cast, no type test and no "any child of" type. |
| A class's protections are part of its type; children are checked again when a parent changes; the build stops if a protection got weaker | **The first two hold.** Every build checks the whole program, and a parent's field is always judged by the parent's own rules. **"Got weaker" cannot be enforced from the source alone:** the compiler sees today's text and has no record of yesterday's. Deleting `private` from a parent leaves a correct program with less protection. | A child can never be weaker than its parent (R5). Weaker than last week needs a recorded baseline, which is a separate tool (section 10). |

## 3. Holes looked for, and what closes each

| Hole | How it appears in other languages | Here |
|---|---|---|
| A check is skipped | A child overrides `check()` with `return true` | No overriding (R3) |
| A parent's code calls a child's method that it did not expect | Any overridable call the parent makes on itself | A parent's methods are compiled against the parent and always call the parent's own methods (R3) |
| Type confusion (CWE-843) | A wrong downcast | No downcast, no type test (R4) |
| Construction order (CWE-457, CWE-908) | A parent's constructor calls an overridden method on a half-built child | The parent is a complete value before the child exists (R6) |
| A secret or untrusted text is carried out through a parent type | A child with a `Secret` is handed over as its parent, whose type says nothing of it | `a as Person` is the person only. The child's fields are not in it, so there is nothing to carry (R4) |
| A replacement returns untrusted data where trusted was promised | An override with a looser signature | No overriding. If it is ever added, signatures must be compared with labels: `type_eq` in `compiler/ast.cap` treats `Tainted int` and `int` as equal, and would let this through by itself (section 7) |
| **A new method on the parent opens a door on the child** | `KeelPerson` gains `tall(mm)`; now anyone can change the height of an athlete whose training was worked out for the old one | A child that guards anything inherits only what it names (R7). *None of the three starting rules covers this.* |
| **Someone keeps hold of the parent and changes it behind the child's back** | The parent object was made first and is still held elsewhere | The parent must be new, and the compiler must see that nobody else holds it (R6). *Not covered by the starting rules. Section 9 shows it working against today's hand-written form.* |
| **A parent's own method hands the parent out** | An inherited method ends in `return self;` with result `Person`, or puts `self` in a list. Outside code now holds the parent and can call what the child did not offer | Only methods that do not keep `self` can be called on a guarded child's parent (R7). *Not covered by the starting rules. Found by the proofs thread, by reading.* |
| **A child's new fields are less protected than its parent's** | A `sensitive` parent, and a child that adds a diagnosis anyone may read | Parents with such rules cannot be extended (R5). *Not covered by the starting rules; section 9.* |
| A linear value is lost or released twice | A copy or a view of a resource | `linear` structs cannot be extended (R5) |
| A lock is bypassed | A child's field, or a parent's method, reached without the lock | `lockable` structs cannot be extended (R5) |
| An actor shares state | A reference to an actor's parent part | Actors neither extend nor are extended (R5). An actor may *hold* a struct that extends another |
| A grant is used for the wrong object | A grant for a parent accepted for a child | Policies take exact types, and a grant is bound to the object's identity. Unchanged |
| The parent's version is called to dodge the child's stricter one | `Person.m(athlete)` | A guarded child's person cannot be reached from outside its file, so the parent's method is not there to call (R7) |
| Two parents disagree | Multiple inheritance (CWE-1055) | One parent (R1) |
| Chains nobody can follow | CWE-1074 | At most 8 levels (R1) |

## 4. Rules

**R1. One parent, by invitation.** `struct C extends P { ... }` requires `P` to be declared
`open struct P`. `export open struct` may be extended from any file that can see it, and
`open struct` without `export` only in its own file. A struct has at most one parent, a chain has at
most 8 levels, and a cycle is an error. In v0.1 neither `P` nor `C` is generic. `open`, `extends`,
`offering` and `as` are words only in these positions and stay free as names.

**R2. A child has everything its parent has.** `c.f` and `c.m(...)` find the child's own members first,
then the parent's, and so on up. No level may declare a field or method with the name of an inherited
one, so what a name means never depends on which is found first. If a parent later gains a name that
a child already uses, the build stops at the child, except under R7.

**R3. Nothing is overridden.** Inside `P`'s methods `self` is a `P`, and a call on it is `P`'s own
method, whoever the child is. Which code a call runs is fixed before the program runs and can be read
from the source.

**R4. The parent inside.** `c as P` is the `P` inside `c`: the same object each time, not a copy, so a
change made through it shows in `c`. It is written out and never implied, so `assignable` does not
change. There is no way from a `P` to the `C` around it, no test for which child something is, and no
type meaning "any child of `P`". A list of people from different sports is
`List<Person>`, filled with `x as Person`. A list that must give the players back is an enum of them.

**R5. Protection.**
- `open` cannot be combined with `sensitive`, `linear`, `lockable` or `actor`, and no struct of
  Seachest can be open. It can be combined with `opaque`: outside its file nobody can make one except
  through its own functions, and that stays true for a child (R6). A child cannot be `sensitive`, `linear`, `lockable` or `actor`.
- `public struct C extends P` requires `P` to be `public` too.
- A field of `P` is always reached as a field of `P`. If it is `private` it belongs to `P`'s file, and
  the child cannot read, write or initialise it.
- A struct that a route's loader returns cannot extend another. The compiler matches its fields, in order, to the
  policy's parameters, and the held parent would count as one.
- An `impl` for `P` is not one for `C`. Whoever wrote it had not seen the child. The child writes its own,
  which may call the inherited methods.

**R6. The parent is made first, and is new.** `new C{P: e, skill: 3}` gives the parent's value under the
parent's name. `e` is evaluated before `C` exists, so there is no half-built child and no constructor
order to get wrong, and `P`'s private fields are set only by `P`'s own functions. `e` must be new and
held by nobody else:
- `new P{...}` written there; or
- a call of a *maker*: a function each of whose `return`s is itself one of these forms; or
- either of those followed by calls of `Self` methods (R8) that do not keep `self`, as in
  `keel_person(7).tall(1690)`.

A method *does not keep* `self` if it uses it only to reach a field, to call another method of which the same is
true, or in `return self`. It may not store it, pass it, or capture it in a closure. A value that has been given a
name is refused in v0.1, even if nothing else was done with it. The rule can be decided from the text of the functions,
and refuses what it cannot decide.

It covers the parent object. An object that a parent's *field* refers to can still be shared, as it can
for any struct today, and remains the parent's own module's business.

**R7. A child that guards something names what it offers.** If `C` is `opaque` or has a `private` field, it
must say which inherited methods the rest of the program may use:

```java
export open opaque struct KeelAthlete extends KeelPerson offering wearing, doing, photo {
    Able able;
    KeelAthlete tall(int mm) { ... }     // its own: changing a body starts the training again
}
```

- Outside `C`'s file, only the named methods are inherited. The parent's fields, its other methods and
  `c as P` are not available there.
- Inside `C`'s file everything is, and `C` may declare a method with the name of one it does not offer.
  This is not overriding: the parent's code never calls it (R3), and outside only one is visible.
- **A parent's method may be offered, or called on the child by its own file, only if it does not keep `self`**
  (R6 defines this, and it reaches every method that one calls on `self`). If a later parent begins to keep `self`,
  the build stops at the child. In the child's file `c as P` is the one deliberate way to hand the parent on, and what
  the file does with it is its own responsibility, as with any private field.
- There is no "offer everything". An improvement to an offered method reaches the child by itself. A
  *new* method reaches it when the child's author adds the name.
- A guarded child can be a parent too. Its own children in other files see what anyone there sees: what it
  declares and what it offers. So `KeelFootballer extends KeelAthlete` can use `photo`, and cannot reach
  the person to change their height.
- A child with nothing private offers everything without saying so. It has nothing to protect.
- With fields private unless marked `public`, most children guard something, so most will carry an `offering`
  list. That is the safe default and is kept: forgetting to list a method hides it, and never exposes it.
- The held parent is not itself a field the author wrote, so it does not make a child guarded, and does not by
  itself stop one being sent to an actor. Its own fields decide that, as they do for any `Person`: a child can be
  sent only if every field at every level is `public`.

**R8. Methods that hand back the object.** Keel's calls are chained: `keel_person(7).tall(1690).aged(26)`.
Declared as returning `KeelPerson`, an inherited `tall` would turn an athlete into a person halfway along the
chain. So a method may have the result `Self`:

```java
open struct KeelPerson { Self tall(int mm) { self.tall_mm = mm; return self; } }
```

Every `return` in it must be `return self;`. On a child, the call gives back the child it was called on,
which is evaluated once. `Self` may be used only as such a result.

## 5. What it is rewritten into

| Written | Becomes |
|---|---|
| `struct C extends P { public int skill; }` | `struct C { P parent$; public int skill; }` |
| `c.tall`, `c.age()` | `c.parent$.tall`, `c.parent$.age()` |
| `c as P` | `c.parent$` |
| `new C{P: e, skill: 3}` | `new C{parent$: e, skill: 3}` |
| `c.tall(9)` with result `Self` | `c` is evaluated once, `parent$.tall(9)` is called on it, and the value is `c` |

`$` cannot appear in a written name, so `parent$` cannot be written or collide (`docs/SPEC.md`,
"Generated names cannot be written"). In a guarded child `parent$` is private to the child's file.

**A guarded child's offered methods are the exception to the second row.** CCAM checks privacy again
(`private_to` on a record's field), so a call from another file must not read `parent$` where it is written.
For each offered method the compiler makes a small method of the child, in the child's own module, that reads
`parent$` and calls the parent's method. Callers in other files call that. The boundary is then the same one in the
source checker, in CCAM and in the proof, and none of them needs an exemption.

What follows:

- **The rules are inherited because there are none to rewrite.** A parent's field is an access to a `P`,
  and is judged as one. Whether a child can be sent to an actor, what a public route may show, where a
  label goes and what may be printed are all worked out by the existing rules from an ordinary struct.
- **CCAM, both backends, the runtimes and the proofs from CCAM down see nothing new.** No virtual table,
  no indirect call, no run-time type.
- **Program size.** A parent's method is compiled once, however many children there are; a guarded child adds
  one short forwarding method for each name it offers. Copying it into
  each child would be the other way to do this, and Keel's people alone already use 230,313 of the
  250,000 nodes a program may have.
- **Cost at run time.** One more object for each level, and one more step to reach a parent's field.

The rewriting needs the type of the receiver, so it belongs where the checker resolves a field or a method, which
is after generics are instantiated. The instantiation pass cannot do it: `generic_recv_type` knows names, fields and
list elements, and says nothing about call results, so it would miss every chain. Two consequences:

- A member that cannot be resolved is an error, never passed over.
- Where instantiation infers a type argument from a field, it must look through parents too, or say that the
  argument has to be written out.

Every pass after the checker sees the rewritten program. Messages say `Person` and never `parent$`. Stage 0 has no types, so it refuses `extends`,
and the compiler's own sources and Seachest do not use it.

## 6. What must be shown before it is merged

Where each is shown is in section 11.

1. **Twin programs.** For each accepted test, the same program with the holding written by hand gives
   byte-for-byte the same C and the same native program, apart from the generated name.
2. **One refused program for each rule**, and for each hole in section 3.
3. **The mixture table.** `extends` against every struct modifier, `private`, generics, interfaces,
   closures, actors, sendability, public routes, input labels, and constants read too early, each accepted
   or refused as this document says.
4. **Two files.** A guarded child used from a second file, through both backends and in the CCAM corpus.
5. **Authorisation is unchanged** (interface I05, sections 4.5 and 8). For each of its rules R1, R2, R3, L1 and L2, a
   program with an inherited field or method and its twin are both refused, or both accepted.
6. **R6 and R7 from every side.** Every way of keeping the parent is refused, before the child is made and through
   an offered method: a field, a list, a closure, an argument, a returned value, a second name, and a method called by
   the method.
7. A model in Lean, building on `Visibility.lean`, the model of private fields there already. Two statements:
   - in every state an accepted program can reach, the parent object inside a guarded child is referred to only by
     that child, by code in the child's file (and what that code hands on with `c as P`), or by a parent's method while
     it runs. This needs R6, R7 and the rule on keeping `self` together, and is false without any one of them;
   - no accepted expression turns a `P` into a `C`.
8. The CWE catalogue says that inheritance does not exist (CWE-1045, 1055, 1062, 1074, 1086, 1087 and
   1091). Those entries must be rewritten with the reason that then applies, or say honestly that it no
   longer is one: a class with many children (CWE-1086) becomes expressible.

## 7. Overriding, if it is ever wanted

**Decided:** David chose "Never replace, only add" on 27 December 2026 (Melbourne). The thread that builds
Keel's people and athletes knows of no level that needs to replace what its parent does, and of no mixed
list that must be turned back into its kinds; it has not asked every sport.

What overriding is used for has other forms already, and each is visible where it is used:

- **The parent lets something vary:** it takes a function value or an enum. Temperament in Keel's players
  is a value given when they are made.
- **The same operation on unlike things:** an interface, resolved before the program runs.
- **A child wants its own version for its own users:** R7.

If a real need is left, a later version could let a parent mark a method `replaceable`. That would need at
least: the same signature exactly, labels, `const` and `take` included; no policy, access rule or protected
function able to reach a replaceable method; `c as P` refused once something is replaced, since the person
inside would answer differently from the athlete; and a copy, for each child, of every parent method that
reaches one. The first thing it would bring back is a home-made check that a child can switch off, and no rule
here can detect that. Adding it would need a new decision by David.

## 8. Is inheritance needed at all?

Holding the parent by hand works today in both backends and already gives "improve it once". This adds:

- shorter programs: `a.age()` in place of `a.person.age()`, with no forwarding methods;
- three protections that hand-written holding does not have: a parent nobody else holds (R6), a list of what is
  offered (R7) and no weaker child (R5).

It does not make a program faster or let it do anything it could not do before. Nothing in Keel needs to
wait for it.

**Moving Keel later.** These make it a change of declaration and not a rewrite:

1. Hold exactly one parent, in a field used for nothing else, and give it when the object is made.
2. Never give two levels a member with the same name, unless the child hides its parent.
3. Reach a parent from outside through methods or one function, not through `a.person.body.x`.
4. Make the parent there and then, from its own function, and keep no other name for it.
5. Keep children whose numbers depend on each other (training and body) `opaque`, with a short list of
   forwarding methods. That list becomes `offering`.

## 9. Experiments

Run with the compiler of #1355 at `9b59bbd9`, on the hand-written form (`struct Athlete { Person parent; ... }`).

| Program | Result |
|---|---|
| `struct Athlete extends Person` | refused by the parser |
| An athlete given where a person is wanted, and the reverse | both refused, type mismatch |
| The child's file reads, writes or initialises the parent's `private` field | refused, `CAP-PRIVATE` |
| An `opaque` child's parent reached from another file | refused, `CAP-PRIVATE` |
| A public child's plain parent shown by a public route | refused, `CWE-862` |
| Plain child of a `linear` parent | refused, `CWE-772` |
| A `lockable` parent's field without its lock | refused, `CWE-667` |
| A `Secret` in a child, printed; and the child's sendable class | refused, `CWE-532`; NotSendable |
| **Plain child of a `sensitive` parent, its own new field printed with no grant** | **accepted**, so R5 is needed |
| **Two athletes made from one person** | **accepted**: changing one changes the other |
| **An `opaque` athlete made from a person the caller kept; the caller changes the person** | **accepted**: the sealed athlete's result changed from 1705 to 14, so R6 is needed |

The last three are not faults in today's compiler. They are what holding a reference means, and what a
word like "inherits" would wrongly suggest cannot happen.

## 10. Open

- **For David:** the merge.
- **Protections across time.** A file recording each exported struct's protections, checked in CI, would
  stop a build when one gets weaker. It is useful for every struct and not only for parents, so it is a proposal of
  its own.
- **R6's friction.** It needs a check of its own. The one #1355 has for sending a `Secret` (`check_giving`) starts only
  from the built-ins that issue secrets and handles, and does not fit. Whether refusing named values gets in Keel's
  way has not been tried.
- **Generic parents and children** are left out of v0.1.
- **G1.** The first frozen profile of interface I01 covers `int`, `bool` and direct calls only and
  rejects structs, so this does not change it. It would belong to a later profile. I05 states
  authorisation rules for the whole language; section 6, item 5 is the evidence it needs. The G1 thread
  searched all seven contracts on 27 December and found no clause this contradicts. To respect when building: the
  scalar profile keeps refusing `extends`; generated forwarding methods count towards, or are shown not to
  escape, the limit of 250,000 syntax nodes; and a breach of an authority or label rule keeps its existing error
  code, because I05 section 6.1 is a closed list.

## 11. As built

**Settled while building.** Each is the stricter reading of a rule above.

- Returning `self` counts as not keeping it only in a method whose result is `Self`. A plain method that returns its
  receiver as a `Person` hands the parent out, and cannot be offered or called on a guarding child.
- `self as Grandparent`, and the result of a `Self` method called on `self`, are followed as `self` is.
- The parent inside cannot be replaced: `(a as Person) = p` is refused. Without this rule R6 could be got round after
  the child was made.
- `offering` on a child with nothing private is an error, since that child offers everything. A guarding child
  without it offers nothing.
- A child's field cannot have its parent's name, which `new C{P: ...}` uses.
- R2 covers the parent's private names too. A parent that adds a private field with a name a child uses
  stops the build at the child.
- A function that reaches itself is not a maker, nor is a closure.
- `(c as P).x` needs its parentheses.
- A top-level function `P__m` can be called as `p.m()`. In a family, a parent or a child, such a function must be a method in
  every way, with the struct itself as `self`. The review of #1429 found that `int P__leak(P me, ...)` could otherwise keep the
  parent when a guarding child's own file called `self.leak(...)`, and it could have stood in for an inherited method.

**How it is rewritten.** The methods made for a child follow the child's own, in the child's module: `C__m` for
each offered method, and `$self$C__m`, which no program can name, for each inherited `Self` method that the program calls. They
are charged to the limit of 250,000 syntax nodes.

**Where section 6 is shown.**

| Item | Shown by |
|---|---|
| 1, twins | `tests/inheritance/run.py`: each `tests/accept/extends*.cap` and its twin give the same C, apart from generated names and line directives, and byte for byte the same native program. Stage 0, which has no inheritance, runs the twins and prints the same output |
| 2, 3 and 6, refusals | `tests/reject/extends_*.cap`, one program for each rule, hole and way of keeping the parent; `tests/actors/extends_*.cap` for actors |
| 3, accepted mixtures | `tests/accept/extends_mixture.cap` |
| 4, two files | `tests/accept/extends_two_files.cap`, both backends. **Not yet in the CCAM corpus**, which arrives with #1398 |
| 5, authorisation | `tests/inheritance/authorisation.py`: R1, R2, R3, L1 and L2, inherited and held |
| 7, Lean | Both statements proved in the thread that proves the compiler, on #1399 (`Inheritance.lean`, `LEAN-INHERITANCE-PROOF.md`), of these rules and not of the checker's code. It leaves out generics, interfaces, enums, actors, labels and what `offering` hides |
| 8, weaknesses | `tests/cwe/atlas.py` tests CWE-1055 and CWE-1074; `tests/cwe/catalogue.csv` says that CWE-1062 and CWE-1086 can now be written, and why neither is a safety property |
| Size limit, stage 0 | `tests/inheritance/limits.py` |
