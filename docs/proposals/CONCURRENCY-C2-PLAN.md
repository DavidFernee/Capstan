# Concurrency C2: ownership for scopes, tasks and messages — plan of work

Language lane, 8 December 2026. A proposal for review, not an adopted design. It describes only
the work it proposes; edits it suggests to shared documents go to the docs lane through #25.

## 1. Where concurrency stands

- **Design, merged.** `docs/architecture/CONCURRENCY-SAFETY-CORE.md` (#239) and the research
  programme (#248, `docs/research/CONCURRENCY-*.md`).
- **Executable models, merged.** The bounded task/channel reference machine (#254), the wait-for
  classifier, the transition graph and the protocol refinement bridge, all under `verification/`
  and run by `tests/run.sh`. These are bounded tests, not proofs. Issue #249 (T0–T4) is open.
- **First library slice, in review.** #939, Watch (C1): a single-threaded event loop with timers,
  a bounded mailbox and cancellable nested scopes. It is stacked on #938, and through it on #937,
  which has merged. Scope and timer ids are integers checked at run time.
- **In the language.** `linear struct` (K1.1) and `lockable struct` (K1.2) exist. There is no
  task, scope or channel construct, and no `Transfer` or `Share` predicate.

The design map's v0.7 entry asks first for structured task lifetimes, ownership transfer and
bounded channels. The safety core orders the work as calculus (§12 step 2), then a checker
prototype (step 3), then the deterministic task machine (step 4). Watch's own §7 names C2 as
"linear scope handles". This plan covers that step, the language support it needs, and nothing
beyond it.

## 2. What K1.1 already gives, checked on 8 December

I wrote probes against the top of the language stack (#953–#973: generics, interfaces, `?`,
visibility and closures), using a `linear struct H` with `acquire` and `release`.

These are rejected, as they should be:

- dropping one through a generic function (`void forget<T>(T x) {}`);
- a generic struct holding two copies (`Pair<H>`);
- `List<H>`;
- a closure capturing one;
- a discarded call result;
- an early return through `?` while one is held;
- a second release through an interface method (`x.close(); x.close();`).

These are accepted, and correctly so:

- returning one from a closure;
- `T?` of one from a generic function;
- releasing one through an interface method.

So the exactly-once discipline survives every v0.5 feature. What it cannot yet express is listed
next.

## 3. Language work (this lane)

**L1. Linear payloads in enum values.** Today `Result<H, E>` is rejected ("linear values cannot
be stored in enum values"). C2 needs it for three things:

- a fallible acquire, such as `Result<Scope, WatchError>`;
- a receive outcome, such as `Received<T> { Message(T), Closed, Cancelled }`;
- `?` on either of those.

The rule: an enum value holding a linear payload is itself linear. A `match` on it consumes it,
and every case that binds a linear payload binds an obligation, which is checked like any local
variable. `?` moves the payload out on success and the error out on failure. `if (let ...)`
stays as it is for `T?`.

**L2. Linear fields in linear structs.** Owned composition. Examples: a task handle that owns its
scope, or an envelope that owns its message. Fields of ordinary structs, collections and
constants stay forbidden. Moving the outer value moves its fields. A value with linear fields can
be ended only in its own module, by a destructuring `let` that takes every field as a new
obligation. `destroy(v)` stays limited to structs without linear fields.

**L3. Borrowing interface methods (done in #961, §7).** An ordinary method borrows `self`, but an interface method
today takes `self` by value. Calling `peek` on a linear value therefore consumes it. Interfaces
need a borrowing receiver, declared in the interface, so that both kinds of method are possible
and the call site says which happened.

**L4. `Transfer` and `Share`, sealed and structural.** These are built-in constraints, `T:
Transfer` and `T: Share`, derived from the type's structure as safety core §3.1 says. That
covers fields, enum payloads, optionals, collections and function types. Closure environments
are covered because defunctionalisation makes them enum payloads. There are no user impls and no
assertion escape. In C2 they are checked but nothing is run in parallel. Their purpose is that a
channel's payload and a spawned task's inputs have the right signatures before C4 needs them.

**L5. A bounded queue of linear values: `Ring<T>`, built in (decided, §7).** A channel buffer
holds messages it owns. Collections cannot hold linear values, and no library can build such a
queue without an escape that Capstan does not have, so the compiler and runtime provide one:
a fixed capacity set at creation, `put` consuming its argument and refusing when full (giving
the value back), and `take` returning `T?`. A `Ring` holding linear values is itself linear and
can be ended only when empty.

For each item, the language lane delivers:

- the checker change, with SPEC text and a `decl.linear` coverage tag;
- accept, reject and diagnostic tests, including a negative test for every rule;
- agreement of the C, native and stage 0 outputs on the accept tests;
- surviving mutants killed or explained;
- the atlas classifier re-run where a CWE label changes.

## 4. Library work (time lane, Watch)

Watch can begin with what exists today:

- `Scope` becomes a `linear struct`.
- `open_scope(parent)` returns `Scope?` (later `Result<Scope, WatchError>`, after L1).
- `cancel(scope)` borrows.
- `close_scope(scope)` consumes the scope and gives it back, as `Scope?`, when the scope is not
  empty.

A scope that is neither closed nor handed on then fails to compile, which is Watch §7's goal for
C2. Timer ids and message tags can stay integers. Mailbox messages become linear only after L5.
I'll ask the time lane on #25 whether it wants this, and keep to my own files.

## 5. Order and dependencies

1. **Before starting:** the language stack #949–#973 merges, so that L1–L4 are designed against
   merged generics, interfaces and closures. The native self-compile heap gate (N5, 64 MiB) also
   needs headroom: the closures branch uses 60 MiB. That headroom is the native-path lead's
   decision.
2. **L1:** a small pull request in this lane. (L3 is already done, in #961.)
3. **Watch's linear `Scope`:** in parallel with L1, in the time lane.
4. **L2, then L4.**
5. **L5, `Ring<T>`:** after L1, because `put` gives a refused value back in its result.
6. **C3 and C4:** as Watch §7 plans them.

## 6. Not claimed

- No new runtime, thread or scheduler. Everything in C2 is checked at compile time, and values
  remain collected references at run time.
- No deadlock freedom, liveness or fairness.
- No proof. T1 (ownership preservation) and T4 (channel conservation) gain a checker that
  enforces the rules they assume. The theorems remain #249's.

## 7. Decisions (David, 8 December)

1. **L5: a built-in bounded queue of linear values.** `Ring<T>` has a fixed capacity; `put`
   consumes its argument and `take` returns `T?`. The compiler and runtime own it, with its own
   tests and mutants. So a sender cannot use a message after a successful send in C2 itself, and
   §3's L5 is part of this plan.
2. **L3: interface methods borrow by default; `take` marks a consuming receiver**
   (`void close(take T self);`). This landed in #961 on 8 December, before any interface had
   merged, together with six reject tests and an accept test that C, native and stage 0 agree on.
   For non-linear types nothing changes.
