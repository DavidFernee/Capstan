# Concurrency to 1.0: where it stands and the plan of work

Runtime lane, 10 December 2026. A proposal for review, not an adopted design. It describes only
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

The smallest surface that is useful (Aldis, Seachest, a worker pool) and keeps every class closed.
Syntax is illustrative; the spec pull request (S1) fixes it.

```capstan
lockable struct Stats { int done; }

int main() {
    Stats st = new Stats{done: 0};            // lockable: shared by reference
    List<int> work = load();                  // ordinary: copied into the task
    Result<Task<int>, SpawnError> r = spawn(|| -> int {
        int sum = 0;
        for (int i = 0; i < work.len(); i += 1) { sum += work[i]; }
        locking (st) { st.done += 1; }
        return sum;
    });
    match (r) {
        case Ok(t) { int s = t.join(); ... }  // Task<int> is linear: joined exactly once
        case Err(e) { ... }                   // task budget or thread creation refused; nothing started
    }
    Channel<Msg> ch = channel<Msg>(64);       // bounded; capacity 1..65,536
    let Channel{tx, rx} = ch;                 // linear Sender<Msg> and Receiver<Msg>
    ...
    match (rx.receive(deadline)) {            // Received<Msg>: Message(m), Closed, Cancelled, TimedOut
        ...
    }
}
```

- **Tasks are OS threads, 1:1** (D2), started by `spawn(closure)`, which copies the closure's
  environment (D1) and returns a linear `Task<R>`. `t.join()` returns `R`; `t.cancel()` requests
  cooperative cancellation and joins. There is no detach. The number of live tasks is bounded
  (`CAPSTAN_MAX_TASKS`, default proposed 256) and refused with a typed error before anything runs.
- **Transfer is a copy** of everything except `Share`-by-construction runtime objects (lockable
  structs and channel endpoints, passed by identity). Strings and other immutable values may be
  shared without copying. Internal aliasing and cycles in the copied graph are preserved.
- **Shared mutable state is lockable structs only.** Fields are plain values, `Share` enums or other
  lockables (A1). `locking` becomes a real lock with FIFO hand-off. Lock order and self-deadlock
  rules are unchanged; nothing that may block can run under a lock (A6).
- **Channels are bounded, MPSC, FIFO**, with linear endpoints. `send` moves (copies) the message and
  returns it on refusal (full with deadline expired, closed, cancelled). Receive distinguishes
  message, closed-and-drained, cancelled and timed-out. Every blocking operation takes a deadline
  (D4).
- **A trap in any task stops the whole program** (D3), exactly as a trap stops a sequential program
  now. Recoverable task errors are ordinary `Result` values returned by the task.
- **Deadlock among tasks, joins and channels is detected the moment it closes** and stops the
  program with error CWE-833 and the cycle (P12).
- **Deterministic mode.** With `CAPSTAN_SCHED_SEED=n` the runtime lets one task run at a time and
  chooses, at every synchronisation point, the next task from a seeded generator. Because safe
  programs are data-race-free by construction, their outcomes are determined by the order of
  synchronisation events, so this mode explores real behaviours, replays any trace, and is the
  oracle against the reference machine and between backends (P12, G3).
- **Not in 1.0:** `async`/`await`, green threads, user atomics, `try_lock`/`try_receive`, priorities,
  scoped borrows across tasks, RCU, sequence locks, per-CPU data, multi-lock by identity
  (`locking (a, b)`), concurrency on ARM64 (refused until its memory-model evidence exists, N5),
  concurrency in stage 0 (refused, E1).

## 4. The pull-request chain

Each is small and stacked on the one before within its series; series can run in parallel where
the dependency column allows. Sizes are rough changed lines including tests. "Lane" is the lane
that should own it under `CLAUDE.md`.

### Series A — checker (language lane). No runtime change; everything lands as compile-time rules first.

| # | Pull request | Closes, and how | Files | Depends | Size | Risks |
|---|---|---|---|---|---|---|
| A1 | **Lockable fields: payloads too.** An enum field of a lockable struct is admitted only if every payload is, recursively, a plain value or another such enum; no function types | data race / unsafe publication through escaped references (§2.1): by construction | `compiler/checker.cap` (`guarded_field_ok`), `tests/reject/lockable_enum_*.cap`, `docs/SPEC.md` K1.2 paragraph | — | ~120 | none: no lockable struct exists outside `tests/` (checked on `main`) |
| A2 | **L1: linear payloads in enum values** (C2 plan) | prerequisite for `Result<Task<R>, SpawnError>`, `Received<T>`, refused sends: message loss/duplication by construction | checker (linear pass), C and native codegen for linear `match`, accept/reject tests, SPEC | — | ~500 | the linear pass's branch-merge rules for `match`; mutants |
| A3 | **L2: linear fields in linear structs** (C2 plan) | `Channel<T>{tx, rx}`, envelopes: endpoint duplication by construction | checker, tests, SPEC | A2 | ~350 | destructuring `let` must take every field |
| A4 | **L4: `Share` and `Transfer`, sealed and structural** | data race: `Share` = immutable scalars/strings/`Tainted`/`Secret`, enums of `Share`, lockable structs, channel endpoints' shared core; `Transfer` = everything copyable, minus `Grant` (identity-bound, already uncapturable, CWE-613), host authorities (linear move only) and anything containing them; no user impls | checker (type predicates, generic constraints `T: Share`/`T: Transfer`), tests for every built-in type and for closures through their defunctionalised environment, SPEC | A1 | ~600 | completeness of the classification for every built-in type; an omission is a hole, so the default for an unclassified type is "neither" (fail closed) |
| A5 | **Constants confined.** A function that reads a constant whose type is not `Share` (directly or through calls) carries a `global` effect; a closure passed to `spawn` may not have it | data race through global mutable state (§2.4): by construction | checker (effect summary on the `lo_summaries` pattern), tests | A4 | ~250 | D5 may choose the stricter rule instead |
| A6 | **`blocks` effect; nothing that may block under a lock.** Builtins that wait (`display_receive`, network and file reads with deadlines, `t.join`, `receive`, `send` on a full channel, sleeps) carry `blocks`; summaries to a fixpoint; any `blocks` call inside `locking` is error CWE-833 | lock held across blocking, and every lock-plus-wait deadlock: by construction | checker (reuse of the K1.4 summary walk), tests through calls, closures, generics, methods and policies | — | ~300 | classifying every existing builtin; unclassified host builtins default to `blocks` |
| A7 | **Stale decisions across critical sections (CWE-367).** A value read under `locking (g)` is labelled with `g`'s path; using it, after that section has ended, to choose or compute a write under a later `locking (g)` in the same function is an error ("re-read it under the same lock") | TOCTOU/atomicity violation between sections, intra-procedurally: by construction | checker (a label on the existing taint-style flow), tests | A1 | ~300 | false positives on legitimate snapshots; D12 decides error vs. narrower rule |
| A8 | **Main-only operations.** `exit()` and the host-authority issuers stay callable only from `main` and tests, now also never from a spawned closure (the existing rule, extended through `spawn`) | a task ending the process with other tasks' linear resources open; authority duplication | checker, tests | A4 | ~100 | — |

`Ring<T>` (C2 L5, decided) is single-task and stays in the C2 plan; channels do not depend on it.

### Series S — specification and model (docs lane for shared files; runtime lane for its own design note)

| # | Pull request | What | Files | Depends | Size |
|---|---|---|---|---|---|
| S1 | **Concurrency v1 surface and semantics** | the §3 surface made exact: typing rules, outcomes, linearisation points, deadline rules, trap and cancellation semantics, the DRF-SC statement that defines deterministic mode; records David's decisions from §5 | new `docs/architecture/CONCURRENCY-V1.md`; `docs/SPEC.md` section; `spec/not-yet-stable.md` row (docs lane) | decisions | ~600 |
| S2 | **Reference machine to the v1 surface** | `verification/concurrency_model.cap` extended to spawn/join/cancel, MPSC channels with deadlines, lockable locks and knot detection, so it can be the oracle for P12 | `verification/concurrency_*.cap`, `tests/run.sh` registration | S1 | ~800 |

### Series P — C backend and runtime (runtime lane)

| # | Pull request | Closes, and how | Files | Depends | Size | Risks |
|---|---|---|---|---|---|---|
| P6 | **Per-thread runtime state, still one thread.** A thread record (stack bounds, altstack, guard, test `jmp_buf`, call-depth state); the output buffer behind a lock with a lock-free signal-time drain; map keys fixed before any task starts | signal-safety and per-thread guard correctness, before threads exist | `runtime/capstan_gc.h`, `runtime/capstan_rt.h`, `tests/runtime/` | — | ~400 | the overflow handler on a non-main stack |
| P7 | **Stop-the-world collector.** Thread registry; an allocation lock; codegen emits a safepoint poll at loop back-edges and function entry (one load of a flag); a thread parks at allocation, at polls and around every blocking runtime call (registers spilled with `setjmp`, stack pointer published); the collector scans every registered stack | use-after-free and lost roots under threads: collector serialised with every mutator | `capstan_gc.h`, `compiler/codegen.cap` (polls), GC stress tests with C-level threads (`tests/gc/`) | P6 | ~900 | the largest risk in the plan: a missed park point is a lost root. Mitigation: parking only inside the runtime, `CAPSTAN_GC_STRESS` under threads, TSan (P13). Poll cost on hot loops to be measured (`bench/`) |
| P8 | **Copy transfer.** Compiler-generated copier per transferred type (monomorphised types are known), sharing immutable values, passing lockables and endpoints by identity, preserving aliasing and cycles with a runtime identity memo; refusal on the heap limit before publication | data race through aliases (§2.2, §2.5): by construction | `compiler/checker.cap` or a lowering pass, `compiler/codegen.cap`, `capstan_rt.h` (memo), tests | A4, P7 | ~700 | copy cost; secrets copied into secret pages |
| P9 | **Tasks.** `spawn`, linear `Task<R>`, `join`, `cancel`; task budget; trap in any task stops the program (D3); cooperative cancellation delivered at blocking points | orphaned tasks, thread exhaustion, teardown races: linear handles and typed refusal | checker (builtins), codegen, `capstan_rt.h` (pthreads with fixed stack size and guard), `tests/accept/`, `tests/reject/`, `tests/runtime/` | A2, A5, A8, P8 | ~900 | pthread failure paths; cancellation at every blocking point |
| P10 | **Lockable at run time.** One mutex per lockable object (FIFO hand-off), `locking` lowers to acquire/release on every exit (`return`, `break`, `continue`, `?`) | lock misuse (CWE-667) and starvation by barging | `codegen.cap` (stop discarding the section, checker.cap:6721), `capstan_rt.h`, tests | P9, A6 | ~400 | exits through `?` and `match` arms |
| P11 | **Channels.** Bounded MPSC FIFO; linear `Sender`/`Receiver`; `send`/`receive` with deadlines and typed outcomes; close; cancellation at one linearisation point; FIFO waiters; buffers counted against the heap limit | message loss/duplication, lost wakeup, waiter leak, unbounded queues | `capstan_rt.h`, checker builtins, codegen, tests, a mapping table to S2 states | A3, P9 | ~1,000 | the wait-registration protocol (threat matrix rows on lost wakeups) |
| P12 | **Deadlock stop and deterministic mode.** Every wait records its potential wakers (join: the child; receive: the tasks holding senders, or channels buffering them; send on full: the receiver's holder; lock: the holder). On each block the runtime checks for a knot of tasks all waiting internally; if so it stops with CWE-833 and prints the cycle. `CAPSTAN_SCHED_SEED` runs tasks one at a time with seeded choice at sync points and can print the trace | join/channel deadlock becomes a safe stop; reproducible interleavings | `capstan_rt.h`, `tests/runtime/`, S2 differential harness | P10, P11, S2 | ~800 | false positives must be impossible (a knot is a real deadlock by definition: G4 proves it); cost bounded by the task cap |
| P13 | **ThreadSanitizer, stress and exhaustive small-program exploration in CI.** A `-fsanitize=thread` job over every concurrency test in free-running mode; seeded stress (many seeds × many tasks); bounded exhaustive exploration of small programs in deterministic mode, compared with S2 | evidence for P6–P12 | `.github/workflows/ci.yml` (CI lane), `tests/run.sh`, `tests/concurrency/` | P12 | ~500 | TSan and the conservative scan of other stacks: if annotations are needed, they are scoped to the scan and justified in the pull request, never a blanket suppression |

### Series N — native backend (native lane), after P12 settles the semantics

| # | Pull request | What | Files | Depends | Size |
|---|---|---|---|---|---|
| N1 | **x64 atomic and fence encodings with HOL proofs**: `LOCK XADD`, `LOCK CMPXCHG`, `XCHG`, `MFENCE` | `lib/hol/x64enc*.cap`, `compiler/native.cap` encoder | — | ~400 |
| N2 | **Native thread layer**: `clone` with TLS, `futex` wait/wake, mmap'd stacks with guard pages, per-thread record through `fs` | `lib/native/rt.cap` | N1 | ~700 |
| N3 | **Precise multi-thread collector**: park at safepoints (each park is a call, so a safepoint record exists), walk every parked thread's frames, polls at back-edges | `rt.cap`, `native.cap` | N2 | ~800 |
| N4 | **Tasks, locks, channels, copy transfer and knot detection in the native runtime**, plus C-versus-native differential runs under identical seeds (traces must be identical) | `rt.cap`, `native.cap`, `tests/native/` | N3, P12 | ~1,500 |
| N5 | **ARM64 refuses `spawn`** until its memory-model evidence (litmus suite, barrier mapping) exists: a compile error, not a silent single-thread fallback | `native.cap` ARM64 path | #921 | ~50 |

### Series E, L, G, D

| # | Pull request | What | Depends | Size |
|---|---|---|---|---|
| E1 | **Stage 0 refuses concurrency** with a clear message; a test that `compiler/` uses none of it (bootstrap lane) | A4 | ~60 |
| L1 | **Standard library**: `std/tasks` (`parallel_map` over a bounded worker pool, built only from `spawn`, channels and lockables); Watch documented as per-task (it is not `Share`, so this already holds); network reads in tasks with deadlines | P11 | ~400 |
| G1 | **HOL: lock-order soundness.** For the summary relation computed by K1.4, a lock taken while others are held is strictly above all of them in a strict partial order, so the lock-wait graph has no cycle | — | ~500 |
| G2 | **HOL: copy transfer separates.** On a heap-graph model, the copier's result shares with the source only `Share` nodes; therefore no mutable location is reachable from two tasks except lockables | A4 | ~700 |
| G3 | **Model: DRF implies sync-order determinism** for the S2 machine, which justifies deterministic mode as an oracle (bounded check first, theorem second) | S2 | research-sized; the bounded check ~400 |
| G4 | **Model: channel conservation and knot soundness/completeness**: every message is in exactly one place; a knot is reported if and only if the tasks in it can never be woken | S2 | ~600 |
| D1 | **Docs lane batch**: DESIGN-MAP v0.7 entry, STATUS row, threat-matrix status column, V1 scorecard row, the stale SPEC sentence (§2.10), `spec/not-yet-stable.md` | after each milestone | small |

### Order and parallelism

```
A1 ─ A4 ─ A5 ─ A8 ┐
A2 ─ A3 ──────────┼─ P9 ─ P10 ─ P11 ─ P12 ─ P13 ─ L1
A6 ───────────────┤        (A6 before P10)
P6 ─ P7 ─ P8 ─────┘
S1 ─ S2 ──────────────────────────── P12, G3, G4
N1 ─ N2 ─ N3 ───────────────────────────────── N4 (after P12)
A7, E1, G1, G2 independent
```

Roughly 25 pull requests and 13,000 changed lines. The C backend milestone (A1–A8, P6–P13, S1–S2)
gives a usable, checked feature; the native milestone (N1–N4) follows it. A feature is advertised
only when its row in the threat matrix's evidence ledger (§6) is filled, per the matrix's release
gate (§8).

## 5. Decisions for David

Each states the options and a recommendation. Nothing in §4 past A1 should start before D1–D4 are
settled, because they change the surface.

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
| D13 | **Secrets and authorities across tasks** | `Secret` copied into secret pages, or move-only; host authorities move-only or main-only | **`Secret`: copied (pointer-free, wiped on collection). Host authorities: move-only, never copied. `Grant`: never crosses** |
| D14 | **Structured scopes** | linear `Task<R>` handles only, or also a `scope { }` construct with fail-fast sibling cancellation | **Handles only for 1.0.** Linearity already forbids detach; with D3 there is no task failure to propagate. A `scope` construct can come with task failure, if ever |

### 5.1 David's decisions (10 December 2026)

- **D1: crossing a task boundary is a deep copy.** Only `Share` values (scalars, strings, `Tainted`, plain enums, runtime endpoints) are shared; everything else is copied by compiler-generated code.
- **D2: the task model is actors, as in Pony, not 1:1 OS threads.** An actor owns its state and its own heap, handles one message at a time, and never blocks: no join, no blocking receive, no lock wait. Actors run on an M:N work-stealing scheduler in both runtimes. Blocking system calls never run on an actor's thread; I/O goes through the event loop (Watch generalised) or an I/O thread that answers with messages. (Chosen after comparing with OS threads: deadlock becomes inexpressible by construction, per-actor heaps remove the stop-the-world collector across threads, and lockables are no longer needed for actor state.)
- **D3: a trap in any actor stops the whole program**, as today.
- **D4: no session types.** Under D2 nothing blocks, so a wait cycle cannot be written; deadlock is inexpressible without them.
- **D15: mailbox exhaustion is made inexpressible, not mitigated** (Pony's weak spot): (1) sending consumes a linear `Credit` for the receiver, issued one per mailbox slot and returned by the runtime when the message is handled, so a full mailbox cannot be written; (2) a message's deep copy is reserved against the receiver's heap budget at send, too large is a typed outcome; (3) `spawn` draws on a spawn budget handed down from `main`, exhausted is a typed outcome; (4) each actor's heap has a quota set at spawn, exceeding it traps (stops the program, D3); (5) the scheduler is fair, a bounded number of messages per actor per turn. Request-reply carries its reply credit implicitly.
- **D16: infinite loops, unbounded recursion and livelock are made inexpressible, language-wide** (David: "Our design principle must always be to make vulnerabilities inexpressible"): (1) every loop and recursion carries a compile-time termination argument — `for` over a finite collection or range; `while` with a `decreases` integer measure bounded below and strictly decreasing, checked by the compiler's prover, refused when unproved; recursive call-graph cycles with a `decreases` measure or structural recursion; (2) each message handler has a step budget set at spawn, exceeding it traps (bounds time, since termination alone does not); (3) every message carries a hop budget like IP's time-to-live: an external event (input, network, timer) starts a full budget, a message sent while handling another inherits it minus one, zero is a typed outcome, so internal activity dies out unless fed from outside. First step: measure how many existing loops and recursions in the compiler, libraries and tests need annotations.

The chain in section 4 is to be revised for D2: P7 (stop-the-world collector across threads), P10 (FIFO locks for user code) and P12's knot detection are no longer needed; a scheduler, per-actor heaps and mailboxes replace them.

## 6. After 1.0

`Frozen<T>` (deep-immutable copies shared without copying), D6(b), D8, `async` with an executor
(Watch scopes as task scopes, C2–C4 of the C1 note), ARM64 concurrency, a real-time profile with
priorities, user atomics with a proved memory model, and session-typed channels that make join and
channel deadlock a compile-time error rather than a safe stop.

## 7. Not claimed

This plan implements nothing. Until each pull request lands with its tests, and the matrix's
evidence ledger has its row, Capstan has no concurrency, and the statements in §1.6's "after"
column are targets, not facts. Model theorems (G1–G4) are about models; the C and native
runtimes are connected to them by differential tests against the reference machine, which is
evidence, not proof.
