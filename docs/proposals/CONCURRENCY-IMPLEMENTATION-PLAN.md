# Concurrency to 1.0: where it stands and the plan of work

Runtime lane, 10 December 2026. **Adopted:** David accepted the actor model and decided D1–D29
on 10 December 2026 (§5.1, §5.4); this is the plan of work. It describes only
the work it proposes; the edits it suggests to shared documents (`docs/DESIGN-MAP.md`,
`docs/STATUS.md`, `docs/SPEC.md`, the threat matrix) go to the docs lane through #1033.

David asked for everything needed to implement concurrency. This document records exactly what
exists on `main` (9f2a52c1), what in the existing design would still leave a vulnerability class
expressible, the decisions that are David's, and a chain of small stacked pull requests from here
to a releasable feature. The governing rule applies throughout: every class is made inexpressible,
or turned into a safe stop; no class is recorded as a known hole.

## 1. Where concurrency stands on `main`

### 1.1 Design documents (merged)

| Document | What it gives | Status |
|---|---|---|
| `docs/architecture/CONCURRENCY-SAFETY-CORE.md` (#239) | ownership categories, structured tasks, bounded channels, ranked locks, SC atomics, effects, proof obligations, §15 decision list | proposal; §15 decisions mostly unsettled |
| `docs/architecture/CONCURRENCY-THREAT-MODEL-AND-ELIMINATION-MATRIX.md` | 37 threat classes, each with a required mechanism; capability tiers 0–4; evidence ledger | requirements, explicitly "not claims" |
| `docs/architecture/CONCURRENCY-C1-EVENT-LOOP.md` + `lib/watch/watch.cap` (#939) | single-threaded event loop: timers, bounded mailbox, cancellable nested scopes | merged and tested; Tier 0 only |
| `docs/proposals/CONCURRENCY-C2-PLAN.md` (#979) | L1–L5: linear enum payloads, linear fields, borrowing interface methods, `Transfer`/`Share`, built-in `Ring<T>` | L3 done (#961); L1, L2, L4, L5 not started |
| `docs/research/CONCURRENCY-*.md` (7 files) | guarantee calculus, protocol automata, blocking/deadlock semantics, multi-waiter semantics, wait-for (AND/OR) analysis, transition-graph refinement, runtime refinement gap (layers S, M, R, P, G, C; gates RR0–RR5) | research; no implementation |
| `docs/DESIGN-MAP.md` §7 K1.2–K1.5, v0.7 | kernel-oriented forms; v0.7 "structured task lifetimes, ownership transfer, bounded channels first" | proposed |
| `docs/architecture/NATIVE-CAPSTAN-GC.md`, `programme/native-compiler/A01-GC-TRACEABILITY.md` GC17, `G1-B05-EFFECTS-CONTRACT.md` | collector is single-threaded by contract; "initial assured profile single-threaded; concurrency needs a separately versioned memory/effect model" | G1 not yet frozen |
| `docs/assurance/V1-RELEASE-SCORECARD.md` | Concurrency row: UNKNOWN | — |

David decisions already recorded: C2 §7 (8 December) — `Ring<T>` is built in; interface methods
borrow unless `take`. Nothing else on concurrency is decided.

### 1.2 In the language and checker

| Feature | Where | State |
|---|---|---|
| `linear struct`, `destroy`, `take` (K1.1) | `compiler/checker.cap` §"linear resources" (≈6205–6650) | exactly-once discipline; survives generics, closures, `?`, interfaces. Linear values cannot be held in enum values (line 6096) or struct fields (6116): L1 and L2 not done |
| `lockable struct`, `locking (path) { }` (K1.2) | `check_locking` (6701) | compile-time only: "the lock does nothing at run time: the block compiles to its body" (6721). Fields restricted to "plain values" |
| `lock_order A < B` (K1.4) | `check_lock_order` (6878) | interprocedural summaries to a fixpoint; same-type nesting rejected; follows closures (through the defunctionalised `apply__…`) and generic instances (probed below); policies may not lock |
| `Transfer`, `Share`, spawn, task, channel, atomic, `async` | — | absent. No keyword, no builtin, no checker rule |
| Stage 0 (`bootstrap/capstan0.py`) | keywords | knows `linear`, `lockable`, `locking`, `lock_order` as keywords; translates to Python without checks |
| Spec | `spec/not-yet-stable.md` row "Linear and lockable structs"; `spec/grammar.ebnf` marks them unstable | nothing in the stable core |

Tests: 37 accept/reject programs mention `linear`, `lockable` or `lock_order`
(`tests/accept/lock_order*.cap`, `tests/reject/lockable_*.cap`, `tests/reject/lock_order_*.cap`, …).

### 1.3 In the runtimes

- **C runtime (`runtime/capstan_rt.h`, `runtime/capstan_gc.h`).** Single-threaded throughout. One
  global collector `cap_gc` (non-moving, conservative mark-sweep) scanning *the current thread's*
  stack and spilled registers; free lists, page tables, the heap limit and secret pages are all
  unsynchronised globals. Other process-wide mutable statics: the output buffer `cap_out_buf` /
  `cap_out_len` (drained from the SIGSEGV handler), `cap_stack_low` and a single `cap_altstack`
  (sigaltstack is per thread), `cap_test_jmp`, `cap_tests_run`, the map hash keys, the Seachest
  flags. `pthread.h` is included only to find the main thread's stack bounds. No thread, mutex,
  atomic or condition variable is used.
- **Native runtime (`lib/native/rt.cap`).** Precise, non-moving mark-sweep with frame descriptors
  and per-call safepoint records; heap state at fixed data-segment offsets (`RT_D_*`). No `clone`,
  `futex`, TLS or atomic instruction; the x64 encoder (`lib/hol/x64enc*.cap`) has no `LOCK`-prefixed
  instruction, `XCHG` or `MFENCE`. ARM64 is in review (#921, #947, #948).
- **CI.** `tests/run.sh` runs ASan+UBSan; there is no ThreadSanitizer job.

### 1.4 Models and proofs

- **Executable bounded models (merged, run by `tests/run.sh`):** `verification/concurrency_model.cap`
  (task/channel reference machine, #254), `concurrency_blocking*.cap`, `concurrency_wait_for.cap`,
  `concurrency_transition_graph.cap`, `concurrency_generated_*graph.cap`,
  `concurrency_protocol_refinement.cap`, `concurrency_assurance_capacity_tests.cap`, and the
  Schooner models. These are bounded tests, not proofs (#249, T0–T4, open).
- **HOL (`lib/hol/`) and Lean (`formal/`):** nothing on concurrency, linearity or locks.
  `formal/README.md` says so explicitly.

### 1.5 Branches and pull requests

No open pull request touches concurrency (open: #1043, #1042, #1041, #1017, #1014, #1013, #1011,
#1001, #981, #971, #969, #968, #948, #947, #921). Branches with commits not on `main` —
`integration/concurrency-*-20261125`, `research/concurrency-reference-machine-v1`,
`validation/concurrency-c1-exact-head-20261125`, `schooner/concurrency-mainline-clean-20261126`,
`schooner/s1-concurrency-model` — are November integration attempts whose files are all on `main`
already; they are stale and carry nothing to recover. `lane/time/watch`, `lane/kernel/k1-linear`,
`claude/c3-linear-proofs` and the `chatgpt/concurrency-*` branches are fully merged.

### 1.6 Per-threat status today

Capstan has one thread, so every shared-memory class is absent today *by the absence of threads*,
not by a rule that would survive adding them. The column "after this plan" says which pull request
(§4) makes the class inexpressible once threads exist, and how.

| Class | Today | After this plan |
|---|---|---|
| Data race (CWE-362) | impossible: one thread | inexpressible: transfer copies (P3, P9); only lockable data and runtime endpoints are shared (A1, A4); constants confined (A5) |
| Unsafe publication | n/a | inexpressible: no shared reference except lockables and endpoints, published by the runtime with release/acquire (P9, P11) |
| Atomicity violation inside one object | lockable sections | by construction: lockable fields reachable only under the lock (K1.2, A1) |
| TOCTOU between two critical sections (CWE-367) | expressible (logical) | rejected for the intra-procedural pattern (A7); David decides the rule's reach (§5, D12) |
| Lock-order deadlock (CWE-833) | rejected statically (K1.4) | unchanged, now with real locks (P10) |
| Self-deadlock | rejected (K1.2/K1.4) | unchanged |
| Lock held across blocking | n/a (no blocking primitives under locks are checked) | rejected statically: `blocks` effect (A6) |
| Join/channel deadlock | n/a | safe stop: run-time knot detection, error CWE-833 before the cycle closes (P12) |
| Lost wakeup, waiter leak | n/a | runtime protocol, model-checked (P11, G4) |
| Message loss/duplication | n/a | linear endpoints and messages (A2, A3), conservation proof (G4) |
| Use-after-free across tasks | GC | unchanged; multi-thread GC (P7, N3) |
| Orphaned/detached task | n/a | inexpressible: `Task<R>` is linear, must be joined (P9) |
| ABA, unsafe reclamation | n/a | inexpressible: no user atomics, no raw pointers (D7) |
| Priority inversion | n/a | inexpressible: no priorities in 1.0 (out of scope; real-time profile later) |
| Livelock / retry storm | n/a | no user spin, try-lock or try-receive in 1.0; blocking ops take deadlines (D4). Logical livelock of an application protocol is not a language class and is not claimed |
| Starvation | n/a | FIFO lock hand-off and FIFO channel waiters (P10, P11): bounded bypass; OS scheduling is an assumption |
| Task/thread/queue exhaustion (CWE-400/770) | Watch bounded | typed refusal before publication: task cap, bounded channels, counted buffers (P9, P11) |
| Signal safety | handler drains output buffer | per-thread altstacks and a lock-free drain (P6); no user signal handlers exist |
| Callback after teardown | none | none: closures run only inside tasks the program joins |
| Fork in a threaded process | `run()` uses posix_spawn | unchanged; no `fork` primitive |
| Cross-task information flow | taint labels | labels are types, preserved by copy; noninterference is a separate workstream |

## 2. What in the existing design would still leave a class expressible

These are findings, checked against `main` with the built compiler. Each is addressed by a pull
request in §4; none is to be recorded and frozen around.

1. **Lockable data escapes its lock through enum fields (confirmed).** `guarded_field_ok`
   (checker.cap:6665) admits any `TY_ENUM`, without looking at payloads. This program compiles and
   prints 42: a `Box` held in an enum field of a lockable struct is read out under the lock and
   mutated outside it.

   ```capstan
   struct Box { int n; }
   enum Slot { Full(Box b), Empty }
   lockable struct G { Slot s; }
   // locking (g) { out = g.s; }  then  match (out) { case Full(b) { b.n = 42; } ... }
   ```

   An enum carrying a closure (`enum F { Act(fn(int) -> int f) }`) is accepted too, and a closure
   captures references. Under threads both are data races. K1.2's promise ("no reference to the
   protected data leaves the lock") is false today. **Fix: A1.**
2. **Moving is not isolation.** Safety core §3.2 says "spawning a task consumes its transferred
   arguments", and C2 plans `Transfer` as a structural predicate. But Capstan structs and
   collections are references and aliases are not tracked (SPEC "Proposed reference values"):
   consuming a variable does not consume the other names for the object, and a linear struct can
   hold an ordinary `List` that its creator still aliases. A structural `Transfer` alone admits
   data races. **Fix: transfer copies (D1, P3, P9).**
3. **There are no immutable aggregates.** Safety core §3.1 "immutable shared" has no Capstan
   counterpart: every struct field is assignable through every alias. Only `int`, `bool`, `string`,
   `Tainted`, `Secret` and enums whose payloads are those are immutable. `Share` must be defined on
   that basis (A4); a `Frozen<T>` deep-immutable copy can come later (§6).
4. **Constants are global mutable state.** spec §7.3: "A constant of a reference type always
   designates the same object; the object itself can be changed through it." `const Box B = new
   Box{n: 1};` followed by `B.n = 5;` compiles. Any task could reach `B`. **Fix: A5 (D5).**
5. **Closures share captured objects.** spec §11: "a captured reference still designates the shared
   object". A spawned closure is therefore a shared-memory channel unless its environment is
   copied at spawn. **Fix: P9 copies the environment (it is an enum payload after
   defunctionalisation, so the copier covers it).**
6. **Scoped borrows across tasks (safety core §15.3).** Capstan has no borrow checker; this option
   must be excluded from 1.0, not deferred with a flag.
7. **"General deadlock freedom is not promised"** (threat matrix §3, §4). Under the governing rule,
   deadlock (CWE-833) must be inexpressible or a safe stop. Static lock order covers lock cycles;
   the rest becomes a run-time stop at the moment the cycle closes (P12, D4). Waiting on the
   environment (I/O) is bounded by mandatory deadlines rather than called a deadlock.
8. **The collector and the native contract.** GC17 requires "reject reentry, concurrent mutation
   and signal-time allocation", and G1-B05 fixes the assured profile as single-threaded. Turning on
   threads silently would break a contract under review; concurrency must be a separately
   versioned profile (D10, N-series).
9. **The overflow handler and the output buffer.** `cap_out_drain` runs in the SIGSEGV handler and
   reads the shared counters; with two threads writing, the drain can observe a torn state, and a
   lock there could deadlock in a signal handler. **Fix: P6.**
10. **A stale sentence in SPEC.md.** "Aliases are not tracked, so two names for one object are two
    paths (taking both can still deadlock at run time)": `lock_order` already rejects nesting two
    locks of the same type, so an aliased pair cannot be nested. The sentence should say so (docs
    lane).

What was probed and holds: lock order through a closure call under a lock, and through a generic
function instantiated with a lockable type, are both rejected (CWE-833).

## 3. The proposed 1.0 surface, in one page

Revised for David's decisions of 10 December (§5.1): D1 deep copy, D2 actors, D3 trap stops the
program, D4 no session types, D15 credits and budgets, D16 termination and step/hop budgets. The
smallest surface that is useful (Aldis, Seachest, a worker pool) and keeps every class closed.
Syntax is illustrative: the keywords, the outcome types and the request-reply form are David's
(§5.3, D17–D20), and the spec pull request (S1) fixes them. §1.6's last column was written for
OS threads and is superseded by the mapping in §4.7.

```capstan
actor struct Counter {
    int total;                                   // actor state: in this actor's own heap
    Link<Printer> out;                           // linear: this actor's credits for the printer

    new(int start, Link<Printer> out) { total = start; this.out = out; }

    behaviour add(int n) { total += n; }         // a behaviour: runs later, one message at a time

    behaviour report(Reply<int> r) { r.answer(total); } // Reply<T> is linear: answered exactly once
}

actor struct Main {
    new(Env env) {
        Budget b = env.budget;                   // linear: actors, heap bytes, mailbox slots
        match (spawn Counter(0, ...) with b.take(actors: 1, heap: 1 << 20, slots: 16)) {
            case Spawned(link) { ... }           // Link<Counter>: all 16 credits for its mailbox
            case Refused(b2, why) { ... }        // budget too small: nothing was created
        }
    }
}

// Sending, inside any behaviour:
match (link.credit()) {                          // Credit<Counter>? : none means no free slot
    case Some(c) {
        match (c.add(5)) {                       // consumes the credit; arguments deep-copied
            case Sent { }
            case Refused(c2, kept, why) { ... }  // hops spent or receiver's heap budget too small;
        }                                        // credit and any linear arguments come back
    }
    case None { link.notify(); }                 // a credit_returned message arrives when one frees
}
```

- **Actors, not threads** (D2). An actor is a declared type with fields, a constructor and
  behaviours. Its fields are reachable only from its own constructor and behaviours; no
  reference to an actor's state leaves it. A behaviour runs to completion, one message at a time,
  and returns nothing. Nothing inside an actor can block: there is no join, no blocking receive, no
  lock wait, no blocking system call (A6). Actors run on an M:N work-stealing scheduler with one
  worker thread per core (P6, N4).
- **Sending is the only interaction, and it needs a credit** (D15.1). Each actor has a mailbox of
  `slots` set at spawn. The spawner receives a linear `Link<A>` holding exactly that many
  credits; `link.split(k)` hands some to another actor (by moving the new `Link` in a message or at
  spawn). A send consumes one linear `Credit<A>`; when the receiver finishes handling the message,
  the runtime returns the credit to the `Link` it came from. A full mailbox cannot be written: there
  is no send without a credit, and the credits for an actor never exceed its slots. Replies and I/O
  completions use slots reserved before the request is made (a reply slot, an I/O slot), never a
  free-standing enqueue.
- **Crossing is a deep copy** (D1). A send copies the argument graph into storage charged to the
  receiver (aliasing and cycles preserved). Only static immutable values (scalars, literal strings,
  enums of those) are shared; every heap object, strings included, is copied. D1 as recorded lists
  strings among the shared values, but under D2's per-actor heaps a shared heap string would be a
  pointer into another actor's heap, so this plan proposes copying them; that is David's (D24). Linear runtime
  objects (`Link`, `Credit`, `Reply`, `Budget`, host authorities if D25 allows) are moved by
  identity, never copied. `Grant` never crosses (it cannot be stored or captured today).
- **Every bound is a reservation, made before anything is published** (D15). The copy's size is
  reserved against the receiver's heap budget at send; too large is the typed `Refused` above.
  `spawn` draws actors, heap and mailbox slots from a linear `Budget` handed down from `main`; too
  little is a typed outcome. The sum of all heap quotas never exceeds `CAPSTAN_HEAP_LIMIT`.
  Allocating past one's own quota (after a collection) traps (D15.4, D3).
- **Time is bounded** (D16). Every loop and recursion carries a termination argument (the
  termination design, separate). Each behaviour has a step budget set at spawn; exceeding it traps.
  Every message carries a hop budget: an external event (input, network, timer, I/O completion)
  starts a full budget, a send made while handling a message inherits it minus one, and zero is the
  typed `Refused(…, HopsSpent)`. Internal activity therefore dies out unless fed from outside.
- **Fair** (D15.5). A worker runs at most a fixed batch of messages from one actor before moving
  it to the back of its queue; with step budgets this bounds how long any runnable actor waits.
- **A trap in any actor stops the whole program** (D3), exactly as a trap stops a sequential program
  now. Recoverable errors are values in messages.
- **I/O never blocks an actor.** Sockets, standard input, timers and display events are handled by
  the scheduler's event loop (Watch generalised); files by a small I/O thread pool. Each request
  reserves an I/O slot in the requester's mailbox; the completion arrives as a message with a full
  hop budget.
- **Sequential programs are unchanged.** `int main()` without actors keeps today's semantics and
  its blocking builtins (D23). An actor program starts from `actor Main`.
- **Deterministic mode.** With `CAPSTAN_SCHED_SEED=n` the runtime uses one worker and chooses the
  next runnable actor and the order of I/O completions from a seeded generator, and can print the
  trace. Actors share no memory, so a program's behaviour is a function of these choices and its
  inputs: this mode replays any run and is the differential oracle between the reference machine,
  the C runtime and the native runtime (P4, N3, G6).
- **Not in 1.0:** any shared mutable memory; user locks in actor programs (§5.3, D27); user atomics;
  `async`/`await`; blocking anything inside an actor; priorities; `Frozen<T>` zero-copy sharing;
  actor garbage collection (actors end by `stop()` or at program end, D22); session types (D4);
  concurrency on ARM64 (refused until its evidence exists, N5); concurrency in stage 0 (refused,
  E1).

## 4. The pull-request chain

Each is small and stacked on the one before within its series; series run in parallel where the
dependency column allows. Sizes are rough changed lines including tests. "Lane" is the lane that
should own it under `CLAUDE.md`. Termination checking (D16.1: `decreases` measures) is being
designed by another agent and is not in this chain; nothing here depends on it, because the step
budget alone bounds every handler (§4.6, G4).

**Dropped from the first chain, and why.** P7 (stop-the-world collector across threads): heaps are
per actor and each is collected only by the worker running its actor. P10 (FIFO runtime locks for
lockables): actor state is never shared, so user code needs no lock. P11 (MPSC channels with
blocking receive and deadlines) and P9 (`Task<R>`, `join`, `cancel`): replaced by mailboxes,
credits and behaviours, which never block. P12 knot detection and the old G4 knot theorem: nothing
waits, so no wait cycle can be written (D4). A7 (stale reads across critical sections) and D12:
there are no critical sections in actor code; a behaviour is itself the atomic unit. The old A6
("nothing that blocks under a lock") becomes "nothing that blocks inside an actor". G1 (lock-order
soundness) moves to the kernel lane with lockables (D27).

### 4.1 Series A — checker (language lane). Compile-time rules first; no runtime change.

| # | Pull request | Inexpressible, and how | Files | Depends | Size | Risk |
|---|---|---|---|---|---|---|
| A2 | **L1: linear payloads in enum values** (C2 plan) | prerequisite for `Spawned(Link)`, `Refused(Credit, …)`, `Some(Credit)`: a credit or reply cannot be dropped or duplicated through a `match` | `compiler/checker.cap` (linear pass), C and native codegen for linear `match`, accept/reject tests, `docs/SPEC.md` | — | ~500 | branch-merge rules for `match`; mutation tests |
| A3 | **L2: linear fields in linear structs and in actors** (C2 plan) | an actor can hold `Link`s, pending `Reply`s and budgets as state; every linear field must be consumed before `stop()` | checker, tests, SPEC | A2 | ~350 | destructuring must take every field |
| A4 | **Sendable classification** (C2 L4 rewritten): `Static` (shared: scalars, literal strings, enums of `Static`), `Copy` (deep-copied: every plain struct, collection and string whose reachable types are all sendable), `Move` (linear runtime objects: `Link`, `Credit`, `Reply`, `Budget`, authorities per D25), and *not sendable* (`Grant`, function values and closures, opaque structs, lockable and linear structs, a `Move` type reached through a struct or collection, anything containing these, unclassified types). As implemented on lane/runtime/sendable (10 December 2026): closures are not sendable, and opaque structs are not sendable because a copy would duplicate state their module relies on being unique (review rv28). Sealed; no user impls; generic constraint `T: Send` | data race through a shared object (§2.2, §2.5): only `Static` values are ever referenced from two actors, and they are immutable. Fail closed: an unclassified built-in type is not sendable | checker (type predicate, generic constraint), tests for every built-in type and for closures through their defunctionalised environment, SPEC | A3 | ~600 | completeness of the classification; the default is "not sendable" |
| A5 | **Constants confined** (D5, re-scoped) | shared mutable global state (§2.4): per D5's answer, either a constant of non-`Static` type may be read only by sequential code and `actor Main`, or every constant must be `Static` | checker (effect summary on the `lo_summaries` pattern), tests | A4 | ~250 | measuring how many constants change |
| A6 | **`blocks` effect; nothing blocks inside an actor.** Waiting builtins (`read_line`, `display_receive`, network and file reads, sleeps, `run()`, `watch` loops) carry `blocks`; summaries to a fixpoint; a `blocks` call reachable from a constructor or behaviour is an error | deadlock (CWE-833) and scheduler starvation by a blocked worker: no actor code can wait on anything | checker (reuse of the K1.4 summary walk), tests through calls, closures, generics, methods and policies | — | ~300 | classifying every builtin; an unclassified host builtin defaults to `blocks`. *As built (#1093): actor Main's constructor may make waiting calls itself, since before its first spawn no other actor exists and A8 lets it call `exit()` and the issuers, several of which block; but every closure it creates must not block, and no waiting call may be reachable after its first spawn (a static rule A11 checks, so P4 need not hold spawned actors back). Main's behaviours are checked. No actor, Main included, may read a constant that can hold a function value (any code can store a closure into it). David's decision 17, 13 December 2026 (#1094)* |
| A8 | **Main-only operations.** `exit()` and the host-authority issuers stay callable only from sequential `main`, `actor Main`'s constructor and tests | an actor ending the process mid-handler; authority duplication | checker, tests | A9 | ~100 | *As built: `exit()` counts as waiting (A6), so no other actor code can reach it. An issuer is called in the constructor itself, not in a function it calls, and an imported module cannot declare actor Main* |
| A9 | **Actor declarations** (D17): actor types, constructor, behaviours; fields reachable only through `this` inside the actor; `this` cannot be stored, returned or sent; behaviours cannot be called directly; behaviour parameters must be sendable | data race on actor state and invariant exposure by reentrancy: nothing outside an actor can name its state, and a behaviour cannot run inside another | checker, parser (`compiler/parser.cap`), tests, SPEC | A4 | ~700 | closures inside a behaviour capturing `this` (they may, but cannot leave the behaviour: covered by A4's not-sendable rule for `this`). *As built: the receiver is `self`, as in every struct; no closure may capture it, since one kept in a field would outlive the behaviour; and no type outside the actor may name it. Programs with actors are checked but refused by every command that builds, until P4* |
| A10 | **Credits, links, replies and outcomes typed** (D18–D20): `link.credit()`, `c.behaviour(args)` consuming `c`, the linear send outcome that must be matched, `Reply<T>` answered or refused exactly once, `link.split`, `link.notify` | mailbox overflow (D15.1) by construction: a send without a credit is a type error; lost or duplicate replies: linearity | checker (builtins on the linear pass), tests | A9 | ~500 | the outcome type's ergonomics (D19). *As built: the types are ordinary linear structs and enums the checker adds to a program with actors. `Kept` holds linear arguments only, and `kept.release()` gives them all up. A message can carry a host handle or a `Secret` when the compiler sees every name the sender has for it (`docs/SPEC.md`, "sendable classification"). This was a step of its own after P4. Making them affine everywhere, as A4 first proposed, would have refused sequential programs that are accepted today* |
| A11 | **Budgets typed**: `Budget` linear, `take`/`split`/`give_back`, `spawn … with` consuming it, typed `Refused`; per-actor-type default budgets in the declaration (D21); in actor Main's constructor, no `blocks` call reachable after its first `spawn` (A6) | spawn and heap exhaustion (D15.3): a spawn without a budget is a type error | checker, tests | A10 | ~300 | *As built: `split` is `take`, since a part of a budget is a budget. Arguments have no names in Capstan, so it is `take(actors, heap, slots)`, and `take_for(A)` takes the declared default. A refused spawn also hands back `kept`, as a send does* |

Unchanged from the first chain: `Ring<T>` (C2 L5, decided) stays single-actor in the C2 plan.
A1 (lockable enum payloads, §2.1) moves to the kernel lane with lockables (D27); it is still worth
landing, because K1.2's promise is false on `main` today.

### 4.2 Series S — specification and model (docs lane for shared files; runtime lane for its own design note)

| # | Pull request | What | Files | Depends | Size |
|---|---|---|---|---|---|
| S1 | **Actors v1: surface and semantics** | the §3 surface made exact: typing rules, the send relation (credit consumed, copy reserved, hop decremented, outcome), handling (credit returned, budget charged), spawn, `stop()`, quiescence and program end, trap semantics, the scheduler's fairness contract, the determinism statement that defines seeded mode; records David's answers to §5.3 | new `docs/architecture/CONCURRENCY-ACTORS-V1.md`; `docs/SPEC.md` section and `spec/not-yet-stable.md` row (docs lane) | §5.3 decisions | ~700 |
| S2 | **Reference machine for actors** | `verification/concurrency_model.cap` rewritten as an actor machine: actors, mailboxes with credits and reserved reply/I/O slots, copy as fresh-node creation, budgets, hops, seeded scheduling and quiescence; bounded exhaustive exploration; it is the oracle for P4, P7 and N3 | `verification/concurrency_*.cap`, `tests/run.sh` registration; retire the blocking, wait-for and knot models (kept in history, removed from the run list only in the same pull request that says why) | S1 | ~900 |

### 4.3 Series P — C backend and runtime (runtime lane)

The order puts the whole actor semantics on one thread first (P2–P5), so it can be tested
deterministically against S2 before any parallelism exists; P6 then adds worker threads without
changing what a program can observe.

| # | Pull request | Inexpressible, and how | Files | Depends | Size | Risk |
|---|---|---|---|---|---|---|
| P1 | **Per-thread runtime state, still one thread** (was P6). A worker record (stack bounds, altstack, guard page, test `jmp_buf`, call depth); the output buffer with a single-writer hand-off and a lock-free signal-time drain; map hash keys fixed before any worker starts (`cap_map_key_init` reads the entropy source, which may wait, and today runs lazily at the first map operation: P1 must run it before any worker starts) | signal-safety and per-thread stack-guard correctness, before threads exist (§2.9) | `runtime/capstan_gc.h`, `runtime/capstan_rt.h`, `tests/runtime/` | — | ~400 | the overflow handler on a non-main stack. *As built: `cap_worker` is a thread-local record. The output buffer has one holder at a time; a signal handler on the holder goes ahead, and one on another worker waits for it, so the drain is not lock-free. `cap_workers_prepare` keys the maps before P6 starts any worker. No call depth is kept, because nothing in the C runtime uses one* |
| P2 | **Per-actor heaps, still one thread.** The global `cap_gc` state becomes a `CapHeap` record (free lists, large objects, secret pages, quota, used, reserved) and a current-heap pointer the scheduler sets; pages come from one page allocator that records each page's owning heap. A heap is collected only between its actor's behaviours (roots: the actor's fields and pending messages; no stack scan) or, when an allocation inside a behaviour needs it, with a conservative scan of that behaviour's stack segment only. Debug and CI builds check every marked pointer's page owner and trap on a foreign one. Sequential programs run with one heap and pass every existing test unchanged | use-after-free across actors: no heap is ever collected while another actor could point into it, because none can (G1); global heap exhaustion: quotas are carved from `CAPSTAN_HEAP_LIMIT` at spawn | `runtime/capstan_gc.h`, `capstan_rt.h`, `tests/gc/` | P1 | ~900 | the largest refactor in the plan; mitigated by landing it with one heap first and running `CAPSTAN_GC_STRESS` over the whole suite. *As built: a heap is a `CapHeap`; the collector's functions take one, and `cap_heap` (per thread) names the current one. Each heap has its own page table, so marking needs no lock and never sees a foreign page; closed heaps give their pages to a common pool. Quotas come from a pool taken out of `CAPSTAN_MAX_HEAP` (`cap_heap_reserve`), and count whole 64 KiB pages, one size class each, so a small quota is used up by a few kinds of object: to be measured at P4. The foreign-pointer check is a pass after marking under `CAPSTAN_GC_VERIFY` or `CAPSTAN_GC_GEN_VERIFY`, not part of the marking itself. The scan of a handler's own stack is the worker's stack below the handler. `Static` constants need no place of their own: a constant an actor may read (A6) is a number or a string literal, which is in no heap* |
| P3 | **Copy-on-send generation.** A compiler-generated copier per sendable type (monomorphised types are known): a sizing pass, then reservation against the receiver, then the copy into fresh pages owned by an in-transit region that is adopted by the receiver's heap at handling (no second copy). An identity memo preserves aliasing and cycles; `Secret` is moved, not copied (D25 as revised 11 December 2026); `Tainted` labels are preserved; `Static` values are not copied; `Move` objects are transferred by identity | data race through aliases (§2.2, §2.5), dangling cross-heap pointers: the copy shares nothing mutable with the source (G1); message-size exhaustion: reservation before publication | `compiler/codegen.cap` (or a lowering pass), `capstan_rt.h` (memo, regions), tests including cyclic and aliased graphs and closures | A4, P2 | ~800 | copy cost on large messages (measure in `bench/`); the sizing and copy passes must agree (one generator emits both). *As built: `runtime/capstan_actors.h`. The compiler will write a table of shapes, one for each type (with P4, which first builds an actor), and one walker in the runtime does the sizing and the copy, so they cannot disagree. The walk is a list, not recursion. A copy is packed into blocks of up to 4 KiB (a larger object has its own), text apart from references, which join the receiver's heap when the message is handled: they count for their exact size and not for whole pages, so a promised message always fits. Keeping one small object of a message can keep its 4 KiB block. A refusal for want of room makes the receiver collect in full when it next rests. The walk's own tables are outside every quota, at most a few times the size of the message. Measured on the development container: 0.2 to 0.3 µs for a message of one or two words, 1.3 ms for a list of a million ints, 11 ms for 200,000 strings. `Secret` and host handles wait for the affine rules before P5* |
| P4 | **Actor runtime on one thread, with the seeded scheduler.** Actor records, mailboxes, `Link`/`Credit` counters, reserved reply and I/O slots, spawn with budgets, step-budget charges (a counter at back-edges and function entries, the charging rule of `DETERMINISTIC-EXECUTION-BUDGET.md`), hop counters in message headers, `stop()`, quiescence and program end, trap stops all. The run queue is chosen from `CAPSTAN_SCHED_SEED`; `CAPSTAN_SCHED_TRACE` prints the trace; differential runs against S2 | mailbox exhaustion (credits), spawn and heap exhaustion (budgets), runaway handlers (step budget, trap), message storms (hop budget, typed refusal): each enforced at the one place the runtime admits work | codegen (actor dispatch, behaviour stubs, step charges), `capstan_rt.h`, `tests/actors/`, differential harness | A11, P3, S2 | ~1,200 | step-charge cost on hot loops (measure); the step charge must not be optimised away. *As built: `Link`, `Credit`, `Reply` and `Budget` values refer to records of the runtime, outside every heap, and move in messages by identity. Main runs on the program's heap, beside the constants. A request promises room for its own refusal. An actor nothing can reach is stopped, as David chose on 25 December 2026. A program that would end with a request unanswered stops with CWE-833; that was our choice, accepted with the merge of #1355. Under a seed a batch is one message. The checker's facts about a parameter's range are not used in a handler, whose arguments come from any sender. A program without actors has no step charge. Measured on the development container: 0.3 ns for a step, which makes the tightest loop about 40% slower. The 10⁸ steps of D21 allow such a loop about 0.15 s. File, timer and network messages wait for P5* |
| P5 | **Actor-safe I/O.** Watch generalised into the scheduler's event loop (timers, standard input, sockets made non-blocking, display events) polled when no actor is runnable; file reads and writes on a bounded I/O thread pool that answers with messages; every request takes an I/O slot; completions start a full hop budget | starvation of the scheduler by blocking calls, and completion overflow: no blocking call runs on a worker, and every completion has its slot before the request is made | `capstan_rt.h`, `lib/watch/` (or its successor in `std/`), tests with deadlines in seeded mode | P4, A6 | ~900 | which builtins get asynchronous forms in 1.0 (network and stdin first). *As built so far: timers, as `start_timer(clock, ms, reply_to(b))`. A seeded run has a clock of its own, which moves only when a timer fires. Standard input is `start_read_line(max, reply_to(b))`. Files are `start_dir_read()` and the like, one for each file builtin, done by up to four threads; one actor's are done in order. The network is `start_tcp_connect()`, `start_tcp_send()`, `start_tcp_receive()` and the same for UDP, answered with `NetBytes` that only the network library opens. Display events are left for when Shroud has a program with actors* |
| P6 | **M:N work-stealing scheduler.** `CAPSTAN_WORKERS` threads (default: cores); a Chase–Lev deque per worker; a lock-free MPSC mailbox per actor; an atomic "scheduled" flag so an actor runs on at most one worker; fair batches; idle workers park on a condition variable; the page allocator behind a lock with per-worker caches; a trap sets a global stop flag, other workers stop at their next message boundary or step charge, the trapping worker drains output and exits | data race on actor state: mutual exclusion by the scheduled flag (G3); starvation: fair batches plus step budgets bound every runnable actor's wait (G3); scheduler shutdown races: fail-stop by D3 | `capstan_rt.h`, `tests/actors/`, `tests/runtime/` | P5 | ~1,000 | memory ordering in the deque and mailbox: C11 atomics with the published orderings only, checked by TSan and by the S2 refinement mapping. *As built: `CAPSTAN_WORKERS` threads, each with a queue of the actors it made ready, and one that has none takes the first of another's. Threads are started only when there is work for them. **This is simpler than planned:** one lock guards the queues, the mailboxes and every record of the runtime, in place of the Chase–Lev deques, the lock-free mailboxes and the "scheduled" flag. Handlers, collections and the copying of messages run without it. So there is one order of all sends, and no memory ordering to argue about beyond the lock's. The cost, measured on the development container with four cores: work of about 10 ms a message runs 2.0 times as fast with two workers and 2.6 times with four, while another test run used part of the machine; a program that does nothing but exchange empty messages takes about 0.7 µs a message with one worker and up to twice that with more. The lock-free form is left until a real program needs it. One worker at a time waits for the outside. A stream's operations rest while its actor runs. A heap's quota has a small lock of its own, since its owner and its senders both use it. The page pool has a lock and no caches. The first worker to trap is the only one that reports and prints from then on* |
| P7 | **ThreadSanitizer, stress and exhaustive small-program exploration in CI.** A `-fsanitize=thread` job over every actor test with several workers; seeded stress (many seeds × many actors × GC stress); bounded exhaustive exploration of small programs in seeded mode compared with S2; a fault-injection run that makes every reservation fail in turn | evidence for P1–P6 | `.github/workflows/ci.yml` (CI lane), `tests/run.sh`, `tests/actors/` | P6 | ~500 | TSan and the conservative scan: if an annotation is needed it is scoped to the scan and justified in the pull request, never a blanket suppression. *As built: `tests/actors/stress.py`, run by `tests/run.sh` and so in every CI run, with more seeds, one action more and every refusal under `--full` (trains and the nightly); it needed no lane of its own and no annotation. Every program of up to five actions with at most three actors is explored (six with `--full`), and each step replayed in S2. Its first run found that memory of a used-up budget, link or reply could be allocated again as part of a heap to which a word left over still pointed: harmless for programs, which cannot use the word, but reported by the collector's own check. Such records now keep their memory.* |

P2 also places every Static constant's value (an `int?`, an enum value, a string literal, an enum
computed at start-up: heap objects today) outside any actor heap, because actors read Static
constants in place (A5, `docs/SPEC.md` "Concurrency: constants confined").

### 4.4 Series N — native backend (native lane), after P4 settles the semantics

| # | Pull request | What | Files | Depends | Size | Risk |
|---|---|---|---|---|---|---|
| N1 | **x64 atomic and fence encodings with HOL proofs**: `LOCK CMPXCHG`, `LOCK XADD`, `XCHG`, `MFENCE` (runtime use only: deque, mailbox, flags, credit counters) | `lib/hol/x64enc*.cap`, `compiler/native.cap` encoder | — | ~400 | none beyond the encoder's existing proof pattern. *As built: `rt_atomic_cas`, `rt_atomic_add`, `rt_atomic_swap` and `rt_atomic_fence`, written inline at each use with one register form each, so a program without actors is unchanged. `lib/hol/x64atomic.cap` proves what each stores and returns; that each is one indivisible step, and what `mfence` orders, are assumptions stated there. `tests/native/atomic.py` compares the bytes and runs them.* |
| N2 | **Per-actor heaps in the native runtime, one thread.** Heap state moves from the fixed `RT_D_*` data-segment words into a heap record reached through a per-worker current-heap word; the precise collector walks only the current behaviour's frames (or none, between behaviours). GC17's single-threaded contract is restated per heap: no reentry and no concurrent mutation *of the same heap*; the concurrency profile is a separately versioned contract whose extra hypothesis, heap disjointness, G1 discharges | `lib/native/rt.cap`, `compiler/native.cap`, `programme/native-compiler/` contract note (native lane) | — | ~800 | an extra indirection on every allocation; the existing GC proofs must be re-stated over a heap record, not re-done. *As built: the words stay where they are and describe the heap in use; taking another heap into use puts its 82 words in their place (`rt_actor_heap_use`). So no allocation pays an indirection, and the collector, the allocator and the write barrier are unchanged but for one root. With several workers (N4) each needs its own copy of these words. A program without actors contains none of it but one fixed word and that root. `tests/native/actor_heaps.py`.* |
| N3 | **Native actor runtime on one thread, seeded**: copier, mailboxes, credits, budgets, step and hop counters, the event loop on `epoll`. C and native must produce identical traces under identical seeds and inputs over the whole `tests/actors/` suite | `rt.cap`, `native.cap`, `tests/native/` | N2, P5 | ~1,500 | copier code size; the differential harness is the gate. *As built (~2,800 lines): the copier is one function that follows block descriptors, so no copier is generated. `poll`, not `epoll`: what is waited for is few and changes with every wait. File operations are done by the scheduler itself until N4 brings threads. CAPSTAN_GC_VERIFY also checks that no heap refers into another. `tests/native/actors.py` (same traces as C for 16 seeds of all 21 programs, each reservation refused in turn, planted faults) and `tests/net/actors.py --native`.* |
| N4 | **Native workers**: `clone` with TLS through `fs`, mmap'd stacks with guard pages, `futex` only for idle parking (never reachable from user code), the deque and mailbox on N1's instructions, the I/O pool | `rt.cap` | N1, N3, P6 | ~900 | memory ordering on x64 (TSO) is simpler than ARM64, but the mapping is still stated and litmus-tested. *As built (~1,200 lines): as in P6, one lock guards every queue and mailbox, so there are no lock-free deques; our choice, accepted with the merge of #1355. Each thread has its own copy of the fixed words of N2. There is no separate I/O pool: a free worker does a file operation, and one worker waits in `poll`. A handler claims its heap a part at a time, so that room promised to a message is there. The mapping is in `docs/NATIVE-BACKEND.md` "Actors", and `tests/native/litmus.py` tries it. `tests/native/actors.py` runs every program with 2, 4 and 16 workers and plants 23 faults.* |
| N5 | **ARM64 refuses actors** until its memory-model evidence (litmus suite, barrier mapping) exists: a compile error, not a silent single-thread fallback | `native.cap` ARM64 path | #921 | ~50 | — *Nothing to do yet: this compiler writes no ARM64 code. #921 must bring the refusal with it.* |

### 4.5 Series E, L, G, D

| # | Pull request | What | Depends | Size |
|---|---|---|---|---|
| E1 | **Stage 0 refuses actors** with a clear message; a test that `compiler/` uses none of it (bootstrap lane). *As built: stage 0 refuses them (`tests/run.sh`), and it builds the compiler at every build, so a compiler that used an actor would not build.* | A9 | ~60 |
| L1 | **Standard library**: `std/actors` — a bounded worker pool (`Pool<A>` holding links and splitting credits), request-reply helpers, timers; asynchronous network and standard-input forms; Watch's single-thread API documented as the sequential profile. *As built: `lib/std/actors.cap` has `Pool<A>` and `Gather<T>`. Timers, the network and standard input are the built-in `start_` functions (P5), so there is nothing to wrap. A pool shares credits as links, because only links can be sent; and only the actor's own code can ask to be told of a credit, so a full pool lends it a link to ask with.* | P5 | ~500 |
| G1 | **HOL: copy separation.** On a heap-graph model with heaps labelled by owner: the copier's output is fresh, isomorphic to the source graph (aliasing and cycles preserved), and shares with the source only `Static` nodes; sending preserves the invariant that heaps are pairwise disjoint and every pointer stays inside its owner's heap or the static area. The per-heap GC proofs (C via tests, native via GC17) are instantiated under this invariant. *As built: `lib/hol/actor_copy.cap`, all of it but the last sentence. The collector's proofs are about one heap with nothing outside it changing it, which is what the invariant gives; they are not stated again over it.* | A4 | ~800 |
| G2 | **Model and HOL: credit conservation.** For every actor: credits in all `Link`s + credits in hand + messages queued + the message being handled = slots, at every step; reply and I/O slots likewise; hence no enqueue ever exceeds capacity. Bounded check in S2 first, theorem on the abstract machine second. *As built: `lib/hol/actor_credits.cap`, for any number of actors, links and slots; the bounded check is `verification/actor_machine.cap`.* | S2 | ~500 |
| G3 | **Scheduler: exclusion and fairness.** An actor runs on at most one worker at a time; with batch size B, step budget K and W workers, a runnable actor is scheduled within a bound in B, K and the number of runnable actors. Model-checked on the deque/mailbox/flag protocol at small sizes (including weak orderings the C11 code admits), theorem on the abstract scheduler. *As built: `verification/actor_scheduler.cap` checks exclusion, lost wake-ups and the end for the wake-up rules of both runtimes, and that each rule is needed. As one lock guards the scheduler there are no weak orderings in it to check but the lock's own (N4). `lib/hol/actor_turns.cap` proves the bound: an actor with n before it in the queue is taken after n batches. `once` in `actor_credits.cap` is exclusion.* | S2 | research-sized; bounded check ~500 |
| G4 | **Hop-budget termination.** With no external event after time t, the system reaches quiescence: each handler ends within its step budget (or traps), so each makes at most K sends; each message's hops strictly decrease along a causal chain; so the message tree rooted at each external event is finite (depth ≤ H, branching ≤ K) and the total remaining work is bounded. Does not depend on D16.1's termination checking, only on the step budget. *As built: `lib/hol/actor_hops.cap`, with an explicit bound; the bounded check is `am_work` in `verification/actor_machine.cap`.* | S2 | ~400 |
| G5 | **Seeded determinism.** For the S2 machine: an actor program's observable behaviour is a function of its inputs, the scheduling choices and the completion order; therefore seeded mode replays exactly and the differential oracle is sound. *As built: `lib/hol/actor_replay.cap` proves it of any system whose steps each lead one way. That the runtimes' steps do is tested, by comparing their traces for many seeds (`tests/native/actors.py`), so there is no bounded check beside it.* | S2 | ~400 bounded check; theorem research-sized |
| D1 | **Docs lane batch**: DESIGN-MAP v0.7 entry rewritten for actors, STATUS row, the threat matrix's status column using §4.7 below, V1 scorecard row, the stale SPEC sentence (§2.10), `spec/not-yet-stable.md`. *As done: the threat matrix has a section for actors (3.1) in place of a column, corrected to what was built; the scorecard row stays UNKNOWN, since it is filled in for a release candidate* | after each milestone | small |

### 4.6 Order and parallelism

```
A2 ─ A3 ─ A4 ─ A9 ─ A10 ─ A11 ┐
             └ A5     A8 (A9) │
A6 ───────────────────────────┼──────────── P5
P1 ─ P2 ─ P3 (A4) ────────────┴─ P4 ─ P5 ─ P6 ─ P7 ─ L1
S1 ─ S2 ──────────────────────── P4, G2, G3, G4, G5
N1 ─────────────────────────────────────────── N4
N2 ─ N3 (after P5) ─ N4 (after P6) ; N5 independent
G1 (after A4), E1 (after A9), A1 and G1-lock-order (kernel lane) independent
```

About 30 pull requests and 16,000 changed lines. The C milestone (A2–A11, S1–S2, P1–P7, G1–G2)
gives a usable, checked feature; P4 alone already gives a complete single-threaded actor system,
useful for testing programs before P6. The native milestone (N1–N4) follows. A feature is
advertised only when its row in the threat matrix's evidence ledger is filled, per the matrix's
release gate.

### 4.7 Threat matrix mapping (supersedes §1.6's last column)

The rows are those of `CONCURRENCY-THREAT-MODEL-AND-ELIMINATION-MATRIX.md` §3. That file is shared;
the docs lane copies this mapping into its status column (D1). "Inexpressible" means no program
that compiles can exhibit the class; "safe stop" means the program traps (D3) before the harm.

| Class | Under the actor model | By |
|---|---|---|
| Data races, conflicting unsynchronised access | inexpressible: no memory is shared except immutable statics; actor state is reachable only from its own behaviours, which run one at a time | A4, A9, P3, P6; G1, G3 |
| Use-after-free, dangling task references | inexpressible: no cross-heap pointer exists to dangle; there are no task references, only linear runtime objects | P2, P3; G1 |
| Double free/close/unlock, duplicate completion | inexpressible: credits, replies, links and budgets are linear | A2, A3, A10 |
| Use-after-scope, stack escape | inexpressible: nothing on a stack crosses (copy); `this` cannot escape | A9, P3 |
| Iterator/container invalidation races | inexpressible across actors (no shared container); within an actor it is the sequential language's rule | A4 |
| Torn or non-atomic shared state | inexpressible: no shared mutable state; a behaviour is the atomic unit | A9, P6 |
| Memory-ordering and publication bugs | not in user code (no atomics, D7); runtime orderings checked by TSan, model-checked (G3) and, native, by N1 proofs and litmus tests; ARM64 refused (N5) | P6, P7, N1, N5 |
| ABA, unsafe reclamation | inexpressible: no user atomics or raw pointers; runtime deque/mailbox reclamation covered by G3 and TSan | D7, P7 |
| Lock-order inversion, lock cycles | inexpressible in actor programs (no locks); kernel lockables keep K1.4 | A9, D27 |
| Self-deadlock, recursive locking | as above | D27 |
| Lock held across blocking/callback | inexpressible: no locks and no blocking in actors | A6 |
| Lost wakeups, missed notifications | inexpressible in user code (no waiting); the runtime's idle-parking and scheduled-flag protocol model-checked | P6; G3 |
| Waiter leaks, stale registrations | inexpressible: no waiters; reply and I/O slots are linear reservations returned exactly once | A10; G2 |
| Message loss/duplication/reordering | inexpressible: linear credits and replies; per-pair FIFO order specified (D26) | A10, P4; G2 |
| Close/send/receive races | no close operation; send to a stopped actor is a typed refusal decided at one linearisation point | P4, P6; S2 |
| Cancellation races, skipped cleanup | no cancellation in 1.0; `stop()` requires every linear field consumed | A3, P4 |
| Callback after destruction, teardown race | inexpressible: completions go to reserved slots of a live actor; a stopping actor's reservations are drained before it ends | P4, P5 |
| Reentrancy, invariant exposure | inexpressible: behaviours cannot call each other; a message is handled only after the current one ends | A9 |
| Deadlock (locks, joins, channels, protocols) | inexpressible: nothing waits (D2, D4); a protocol that never answers is a logical error, but `Reply` linearity forces an answer or explicit refusal | A6, A10 |
| Starvation, unfair selection | inexpressible within the stated assumption (the OS runs every worker): fair batches and step budgets | P6; G3 |
| Livelock, retry storms | inexpressible internally: hop budgets make activity die out without external input; handler loops terminate (D16.1) and are step-bounded | P4; G4 |
| Priority inversion | inexpressible: no priorities in 1.0 | — |
| Task/thread/stack/queue exhaustion | inexpressible: actors from the spawn budget, mailboxes by credits, worker count fixed, stacks guarded | A11, P4, P1 |
| Memory and buffer exhaustion | inexpressible as an unaccounted failure: copies reserved at send (typed), quotas carved from the global limit, own over-allocation a safe stop | P2, P3, P4 |
| Cleanup/finalizer stalls | inexpressible: no finalizers; heap wiping of secrets is bounded per page | P2 |
| Scheduler shutdown, worker loss | safe stop: fail-stop on any trap (D3); quiescence is the only normal end | P4, P6 |
| Executor starvation by blocking calls | inexpressible: `blocks` rejected in actors; files on the I/O pool | A6, P5 |
| Cross-task information leakage | labels are types, preserved by copy; noninterference is a separate workstream (not claimed) | P3 |
| Timing/cache/power side channels | not claimed (unchanged) | — |
| Speculative execution | not claimed (unchanged) | — |
| TOCTOU on shared resources | inexpressible for actor state (no sharing); for host resources, the capability I/O API's handles (unchanged) | A9 |
| Logical races, transaction ordering | not a language class; S1 specifies ordering, and per-behaviour atomicity removes interleaving inside a handler | S1 |
| Interrupt, DMA, MMIO races | outside actors; kernel lane (K1.3, D27) | — |
| Foreign-thread entry, FFI races | inexpressible: no FFI thread entry; runtime threads are the only threads | P6 |
| Fault-induced partial state | inexpressible at sends and spawns: reservation before publication, typed refusal leaves no partial state; a trap stops everything | P3, P4; P7 fault injection |
| Unsafe library code | the runtime is the only unverified concurrent code; covered by TSan, S2 differential tests and G3 | P7 |

## 5. Decisions for David

The table below is the first decision list, as put to David before D2; it is kept unchanged as the
record of the options he chose among. §5.1 records his decisions. §5.2 says what became of the rest
of the first list under the actor model, and §5.3 lists the decisions still his. Nothing in §4 past
A2–A4, P1–P2 and N1–N2 should start before D17–D21 are settled, because they fix the surface.

| # | Decision | Options | Recommendation |
|---|---|---|---|
| D1 | **What crossing a task boundary means** | (a) a copy of the mutable graph, sharing only `Share` values and runtime objects; (b) isolation types that prove no alias remains (Pony `iso`, Verona regions): a large type-system addition Capstan has no basis for, since aliases are untracked; (c) move of linear values only | **(a).** It is the only option that closes data races under Capstan's reference semantics without a new alias analysis; it also makes captured closures safe. Cost is a copy per send; `Frozen<T>` (§6) later removes it for large read-only data |
| D2 | **Task model** | (a) 1:1 OS threads; (b) green threads / stack switching; (c) `async`/`await` with an executor | **(a) for 1.0.** Neither backend has continuations; the conservative C collector and the native frame walker both handle real stacks already. `async` is out of 1.0; Watch remains the single-thread event loop inside a task |
| D3 | **A trap inside a task** | (a) the whole program stops, as now; (b) the task fails and `join` reports it | **(a).** It keeps "stops safely" meaning one thing, needs no unwinding of other tasks' linear resources, and recoverable errors are already `Result` values |
| D4 | **Deadlock among joins and channels** | (a) run-time knot detection with a safe stop (CWE-833), plus mandatory deadlines on every blocking operation; (b) deadlines only (a deadlock becomes timeouts); (c) static session types for channels | **(a).** Exact, because every waiter and every potential waker is a runtime object with a known owner; static rules (lock order, A6) already cover lock cycles. (c) is research for after 1.0 |
| D5 | **Constants of mutable type** | (a) an effect: code that reads one cannot run in a spawned task; (b) all constants must be `Share` (breaking existing code) | **(a)** for 1.0; measure how many constants (b) would break and decide (b) for 2.0 |
| D6 | **Collections inside lockable structs** | (a) plain fields only, as now; (b) `List`/`Map` of `Share` elements, usable only as a method receiver or index base inside the section, never as a value | **(a) for the first release, (b) next.** (b) needs a non-escape rule that should be designed on its own |
| D7 | **User atomics** | (a) none in 1.0; (b) SC `int`/`bool` atomics | **(a).** Lockables cover counters; no atomics means ABA and ordering bugs are not expressible. The runtime uses atomics internally, covered by TSan and N1 proofs |
| D8 | **Two locks of one type** (`locking (a, b)` in identity order) | now or later | **Later.** Today it is rejected, which is fail-closed |
| D9 | **Channel topology** | SPSC only, or MPSC with a `Sender.clone()` that is itself linear | **MPSC.** Worker pools need it; knot detection handles the OR-wait it introduces (`CONCURRENCY-WAIT-FOR-ANALYSIS.md` §3) |
| D10 | **Heap and profile** | (a) one shared heap, stop-the-world, concurrency a separately versioned profile outside the G1 single-thread contract; (b) per-task heaps | **(a).** (b) turns a checker bug into dangling cross-heap pointers rather than catching it. The G1 contracts stay single-threaded; concurrency gets its own versioned contract when N-series starts |
| D11 | **Stage 0** | refuse concurrency, or translate it | **Refuse.** The compiler does not need threads; C and native agree under seeds instead |
| D12 | **A7's reach** | error intra-procedurally (A7), warning, or drop | **Error, intra-procedurally**, with the message telling the programmer to re-read under the same lock |
| D13 | **Secrets and authorities across tasks** | `Secret` copied into secret pages, or move-only; host authorities move-only or main-only | **`Secret`: copied (pointer-free, wiped on collection). Host authorities: move-only, never copied. `Grant`: never crosses** *(superseded: re-scoped as D25, and `Secret` moves since 11 December 2026; see the D25 row)* |
| D14 | **Structured scopes** | linear `Task<R>` handles only, or also a `scope { }` construct with fail-fast sibling cancellation | **Handles only for 1.0.** Linearity already forbids detach; with D3 there is no task failure to propagate. A `scope` construct can come with task failure, if ever |

### 5.1 David's decisions (10 December 2026)

- **D1: crossing a task boundary is a deep copy.** Only `Share` values (scalars, strings, `Tainted`, plain enums, runtime endpoints) are shared; everything else is copied by compiler-generated code.
- **D2: the task model is actors, as in Pony, not 1:1 OS threads.** An actor owns its state and its own heap, handles one message at a time, and never blocks: no join, no blocking receive, no lock wait. Actors run on an M:N work-stealing scheduler in both runtimes. Blocking system calls never run on an actor's thread; I/O goes through the event loop (Watch generalised) or an I/O thread that answers with messages. (Chosen after comparing with OS threads: deadlock becomes inexpressible by construction, per-actor heaps remove the stop-the-world collector across threads, and lockables are no longer needed for actor state.)
- **D3: a trap in any actor stops the whole program**, as today.
- **D4: no session types.** Under D2 nothing blocks, so a wait cycle cannot be written; deadlock is inexpressible without them.
- **D15: mailbox exhaustion is made inexpressible, not mitigated** (Pony's weak spot): (1) sending consumes a linear `Credit` for the receiver, issued one per mailbox slot and returned by the runtime when the message is handled, so a full mailbox cannot be written; (2) a message's deep copy is reserved against the receiver's heap budget at send, too large is a typed outcome; (3) `spawn` draws on a spawn budget handed down from `main`, exhausted is a typed outcome; (4) each actor's heap has a quota set at spawn, exceeding it traps (stops the program, D3); (5) the scheduler is fair, a bounded number of messages per actor per turn. Request-reply carries its reply credit implicitly.
- **D16: infinite loops, unbounded recursion and livelock are made inexpressible, language-wide** (David: "Our design principle must always be to make vulnerabilities inexpressible"): (1) every loop and recursion carries a compile-time termination argument — `for` over a finite collection or range; `while` with a `decreases` integer measure bounded below and strictly decreasing, checked by the compiler's prover, refused when unproved; recursive call-graph cycles with a `decreases` measure or structural recursion; (2) each message handler has a step budget set at spawn, exceeding it traps (bounds time, since termination alone does not); (3) every message carries a hop budget like IP's time-to-live: an external event (input, network, timer) starts a full budget, a message sent while handling another inherits it minus one, zero is a typed outcome, so internal activity dies out unless fed from outside. First step: measure how many existing loops and recursions in the compiler, libraries and tests need annotations.

The chain in section 4 is to be revised for D2: P7 (stop-the-world collector across threads), P10 (FIFO locks for user code) and P12's knot detection are no longer needed; a scheduler, per-actor heaps and mailboxes replace them.

### 5.2 The rest of the first list under the actor model

| # | Status | Recommendation now |
|---|---|---|
| D5 | **Open, re-scoped** (A5) | Options: (a) a constant of non-`Static` type may be read only by sequential code and `actor Main`; (b) every constant must be `Static`; (c) each actor gets its own lazily built copy. **(a) for 1.0**, after measuring how many constants (b) would break; (c) silently changes what a constant means and is not recommended. *Measured 13 December 2026 (A5, #1092): 1,836 constants on `main`, 46 not Static, all in tests and specification examples, none in the compiler, libraries, tools or examples; reproduce with `python3 -I tools/concurrency/const_census.py build/capstanc` (with #1092's own table, 1,848 and 52)* |
| D6 | Superseded: no shared collections; lockables go to the kernel lane (D27) | — |
| D7 | **Reaffirm (a)**: no user atomics. With no shared memory they have no use | close as decided, if David agrees |
| D8 | Superseded (kernel lane, D27) | — |
| D9 | Superseded: a mailbox is many-to-one by nature; `link.split` gives several senders | — |
| D10 | Decided by D2: per-actor heaps. The first list's objection (a checker bug becomes a dangling cross-heap pointer) is answered by making the compiler-generated copier the only path between heaps, G1, and P2's owner check in debug and CI builds | — |
| D11 | **Open**: stage 0 | **Refuse actors** (E1); the compiler needs none |
| D12 | Superseded: A7 dropped (no critical sections in actor code) | — |
| D13 | Re-scoped as D25 | — |
| D14 | Superseded: no task handles; actor lifetime is D22 | — |

### 5.3 Decisions still David's

| # | Decision | Options | Recommendation |
|---|---|---|---|
| D17 | **Surface syntax for actors and behaviours** | (a) Pony-like: `actor A { fields; new(…) { } be name(…) { } }`; (b) `actor struct A` with `behaviour` methods, closer to Capstan's `linear struct`/`lockable struct`; (c) an ordinary struct plus `spawn` of a handler table | **(b)**: `actor struct` reads like the existing modifiers and `behaviour` is self-explanatory; it costs one new keyword (`behaviour`), and `actor` joins `linear` and `lockable` as a struct modifier. (a) is shorter but `be` is opaque to a reader new to Pony. (c) loses the checker's grip on who may touch the state |
| D18 | **How credits appear in code** | (a) explicit linear `Credit<A>` taken from a linear `Link<A>` pool, as in §3; returned credits go back to the `Link` automatically, and `link.notify()` asks for one `credit_returned` message (in a reserved slot) when the pool is empty; (b) no credit values: `link.send.add(5)` and a typed `NoCredit` outcome; (c) credits delivered to the sender as messages | **(a).** It is what D15 says — no send can be written without a credit — and it keeps backpressure visible. (b) turns the static rule into a run-time outcome; (c) needs a slot for every returning credit and recurses |
| D19 | **What a refused send or spawn looks like** (the "no credit" case is `None` from `link.credit()`, not a send outcome) | (a) one linear outcome per send, `Sent \| Refused(Credit<A>, Kept, SendRefusal)`, where `Kept` is a generated record of only the message's linear arguments (empty when none; copied arguments stay with the sender anyway) and `SendRefusal` is `HopsSpent`, `ReceiverHeapFull`, `MessageTooLarge`, `Stopped`; (b) separate outcome types per cause; (c) a refused send traps | **(a)** for sends, and the same shape for spawn: `Spawned(Link<A>) \| Refused(Budget, SpawnRefusal)`. (c) would let an attacker who can make a message large turn it into a stop of the whole program |
| D20 | **Request-reply** | (a) explicit: the request carries `Reply<T>` made from a reply slot and naming one of the requester's behaviours, `c.report(reply_to(got_total))`; the answer arrives there as `Answer<T>` = `Value(T) \| Refused(why)`; (b) a promise object with `.then(closure)` whose closure runs as a behaviour of the requester; (c) `await`, which needs continuations and blocks the actor's logical flow | **(a) for 1.0, (b) as sugar after it.** (a) needs no closures across actors and makes the reserved slot explicit; `Reply<T>` is linear, so it must be answered or refused (refusal is how a handler whose hops are spent still discharges it). (c) is excluded by D2 |
| D21 | **Default budgets** | per actor type in its declaration, overridable at spawn within the parent's `Budget`; command-line settings may lower but never raise them | Proposed starting values, to be measured on Aldis and Seachest: mailbox 64 slots; reply slots 16; I/O slots 16; heap quota 16 MiB; step budget 10⁸ steps per behaviour; hop budget 64 (as IP's default TTL); batch 100 messages per turn (Pony's default); `main`'s `Budget` = 1,024 actors and the whole `CAPSTAN_HEAP_LIMIT`; workers = cores |
| D22 | **Actor lifetime and program end** | (a) an actor ends when one of its behaviours calls `stop()` (all linear fields consumed); later sends are refused with `Stopped`; its budget returns to its spawner's `Budget`; the program ends at quiescence (no runnable actor, no pending I/O or timer) with the exit status `actor Main` set; (b) Pony-style actor collection (reference counting plus a cycle detector); (c) actors live until program end | **(a).** (b) is a large distributed protocol with its own proof burden; (c) leaks the spawn budget in long-running servers |
| D23 | **Sequential programs and how an actor program starts** | (a) `int main()` programs keep today's semantics and blocking builtins; a program with `actor Main` is an actor program; a file may not have both; (b) every program becomes an actor program | **(a).** Nothing existing breaks (the compiler itself is sequential), and the `blocks` rule applies only where actors exist |
| D24 | **What "shared" means under per-actor heaps.** D1 (§5.1) lists strings as shared; with per-actor heaps a heap-allocated string referenced from two actors is a cross-heap pointer that the owner's collector could free | (a) only static immutable values (scalars, literal strings, enums of those) are shared; heap strings are copied like everything else; (b) a global immutable heap for strings with reference counting or a global collector | **(a) for 1.0.** (b) reintroduces exactly the cross-heap collection D2 removed. `Frozen<T>` (§6) is the later answer for large read-only data |
| D25 | **Grants, host authorities and secrets across actors** | `Grant`: never crosses, or crosses; host authorities: never cross, move-only by identity, or attenuated copies; `Secret`: copied or never crosses | **`Grant` never crosses** (it is identity-bound and already cannot be stored; the receiver authorises locally). **Host authorities move only** (linear, by identity, at spawn or in a message; the runtime also records the holder and traps on a foreign use as defence in depth). **`Secret` is copied** into the receiver's secret pages and wiped on collection; labels on `Tainted` are preserved. *Revised 11 December 2026 (`docs/architecture/DECISIONS-2026-12-11.md`, decision 1): `Secret` is moved, not copied, so only one copy of the key material exists; the A4 classification makes it Move (`docs/SPEC.md`, "Concurrency: sendable classification")* |
| D26 | **Message ordering** | (a) FIFO per sender–receiver pair; (b) causal order (Pony); (c) no order | **(a).** It is what the MPSC mailbox gives for free and what S2 can state exactly; causal order costs more and is rarely needed once request-reply is explicit |
| D27 | **Lockables and `lock_order`** (decide nothing now; this is the recommendation) | (a) keep them for actor-internal structure; (b) deprecate them; (c) keep them as kernel-profile forms (DESIGN-MAP §7 K1.2–K1.5, where they came from), not used for user concurrency | **(c).** In an actor they protect nothing: a behaviour is already exclusive, and the lock compiles to nothing today. The kernel will still need real locks for SMP and interrupt code, where actors do not apply. So: leave them in `spec/not-yet-stable.md` as kernel forms, land A1 in the kernel lane (K1.2's promise is false on `main` today), and move G1's lock-order proof there. No program outside `tests/` uses them (checked on `main`), so nothing breaks either way |
| D28 | **Which events start a full hop budget** | (a) input, network, I/O completions and timers; (b) the same, but a timer set while handling a message inherits that message's hops | **(a) with a rate bound**: timers count as external (periodic work is legitimate) but each actor has a bounded number of timers with a minimum period, so a timer cannot be used to refresh hops faster than time passes |
| D29 | **Heap accounting at send** | (a) reserve against quota − (used + reserved), refusing typed; the receiver's own allocation past quota after a collection traps; (b) a separate inbox budget per actor | **(a).** One number per actor is simpler to state and to prove; it means an external sender can only ever cause a typed refusal, never a trap in another actor |

## 6. After 1.0

`Frozen<T>` (deep-immutable values shared between actors without copying, in a separately
collected immutable area), promise sugar for request-reply (D20(b)), actor collection (D22(b)),
ARM64 actors, a real-time profile with priorities, and lockable extensions (D6(b), D8) in the kernel
lane. Session types are not planned (D4).

## 7. Not claimed

This plan implements nothing. Until each pull request lands with its tests, and the matrix's
evidence ledger has its row, Capstan has no concurrency, and the statements in §1.6's "after"
column and §4.7 are targets, not facts. Model theorems (G1–G5) are about models; the C and native
runtimes are connected to them by differential tests against the reference machine, which is
evidence, not proof.

### 5.4 David's decisions (10 December 2026, afternoon)

All recommendations in §5.2 and §5.3 are adopted: D17 `actor struct` with `behaviour` methods; D18 explicit linear `Credit` from a `Link`, returned automatically; D19 typed `Sent`/`Refused` outcomes; D20 explicit `Reply<T>`, no `await`; D21 default budgets as listed, to be measured; D22 `stop()`, no actor collection; D23 sequential `main` programs unchanged, actor programs start from `actor Main`; D24 heap strings are copied between actors and only static literals are shared (this refines D1); D25 `Grant` never crosses, host authorities move only, `Secret` copied into secret pages (revised 11 December 2026: `Secret` moves; see the D25 row), `Tainted` labels kept; D26 FIFO per sender-receiver pair; D27 lockables kept for the kernel only; D28 timers are rate-limited external events; D29 message space reserved against the receiver's quota at send. §5.2: D5 constants confined to sequential code and `actor Main`; D7 no user atomics in 1.0; D11 stage 0 refuses actors.
