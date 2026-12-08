# Concurrency slice C1: a single-threaded event loop (Watch)

**Status:** design note and first implementation (lane time). Proposes the smallest concurrency
subset that lets an application run network I/O alongside a user-interface event loop safely,
and records what the first slice establishes and what it does not.
**Follows:** [Concurrency safety core](CONCURRENCY-SAFETY-CORE.md) §12 step 4 ("a deterministic
single-threaded interleaving scheduler first") and §15's default recommendation;
[threat model](CONCURRENCY-THREAT-MODEL-AND-ELIMINATION-MATRIX.md) §5 Tier 0;
[platform programme](PLATFORM-PROGRAMME.md) FND-4.
**Code:** `lib/watch/watch.cap` (on `lib/chronometer/chronometer.cap`), tests in `tests/watch/`.

## 1. The problem

Aldis, the first consumer, is a messenger. It has a Shroud window whose loop blocks in
`display_receive(conn, max, timeout_ms)`, and it needs network I/O at the same time, plus
timeouts: ratchet steps, call setup, reconnect back-off and the device-activation delay. Capstan
has no threads, closures or task types, and none of the ownership predicates of the safety core
(`Transfer`, `Share`, borrows) exist yet. Anything that runs two pieces of Capstan code at once
would need all of those first.

## 2. Options considered

| Option | Needs | Assurance today |
|---|---|---|
| A. OS threads with locks | threads in both runtimes, `Transfer`/`Share`, lock guards that work at run time (K1.2 locks compile to nothing today) | none: no rule rules out a data race |
| B. Structured tasks with green threads, scopes and channels | continuations or stack switching in both backends, linear task handles, transfer typing | design only; §11's theorems are unproved |
| C. **Single-threaded event loop with poll-based readiness** | a clock, timers, a bounded mailbox, cancellable scopes, and later one multi-descriptor readiness wait | Tier 0: one thread, so data races are impossible by construction |

**Chosen: C, as slice C1.** It is the only option whose main safety property (no data races)
holds now without new type rules, because there is exactly one thread. It is also how
interactive programs are already written around Wayland and sockets. Slice C1 keeps option B's
shape, with scopes that own their work, cancellation that cascades, and bounded channels, so
the later task system can reuse its semantics: a C1 scope becomes a task scope, and the mailbox
becomes a bounded channel.

## 3. The C1 model

One `Watch` per thread (and, today, per program), driven by an explicit `Clock`.

- **Run to completion.** The program asks `next()` for one event, handles it, and asks again.
  `next()` never blocks. Handlers are never preempted.
- **One blocking point.** `wait_ms(cap)` says how long the program may block before an event is
  due: 0 if one is ready. The program blocks once, for at most that long, in its own I/O wait
  (`display_receive` today, a multi-descriptor wait later), and then drains `next()` until
  `Idle`.
- **Events:** `Timer(id, scope, tag)`, `Message(scope, tag, value)`, `Cancelled(scope)` and
  `Idle`.
- **Order:** first, cancellation notices, innermost scope first. Then due timers, earliest
  deadline first, with ties in the order they were set. Then one queued message, FIFO.
- **Scopes.** Every timer and message belongs to a scope. Scopes nest up to 16 deep, inside the
  root. `cancel(s)` cancels `s` and every scope inside it, drops their timers and queued
  messages (the others keep their order), and refuses new work for them. Each newly cancelled
  scope is reported once by a `Cancelled` event, so the program can release what it held there
  (cooperative cancellation, safety core §4.2). A scope **closes only when empty**: no open inner
  scope, no timer, no queued message, and its `Cancelled` event delivered. This is the
  structured-concurrency rule that no work outlives its owner (§4.1), checked at run time.
- **Bounded everything** (§10). The mailbox capacity is fixed at creation (1 .. 4,096). There are
  at most 1,024 timers and 256 scopes, and all storage is allocated up front. A refused `post`
  or `after` returns a typed result (`WATCH_FULL`, `WATCH_CANCELLED`, `WATCH_NO_SCOPE`,
  `WATCH_TOO_DEEP`, `WATCH_CLOCK_FAILED`) and changes nothing, so the sender still holds its
  message (§5: cancellation before linearisation keeps ownership with the sender).
- **Send linearisation.** `post` returning `WATCH_OK` is the linearisation point: the message is
  queued. After that, only `cancel` of its scope can remove it, and then it is never delivered.
- **Time.** Timers are `Deadline`s, so they fail closed as timeouts: if the clock fails, every
  timer is due. A security delay must use Chronometer's `Embargo`, never a Watch timer.

## 4. What C1 establishes, and how

| Property | Basis | Evidence |
|---|---|---|
| No data races | one thread; Capstan has no way to start another | by construction; no claim survives adding threads |
| Bounded memory for loop state | fixed tables and ring; refusals change nothing | tests at each bound, one over each bound, and refusal leaving state unchanged |
| Message conservation | every accepted message is delivered once, dropped by its scope's cancellation, or still queued | randomised invariant test (8 seeds × 3,000 operations) checks `posted = delivered + dropped + queued` after every step |
| FIFO, and cancellation never reorders | ring buffer with a compaction that keeps order | ring wrap test; invariant test checks delivered values strictly increase |
| Nothing is delivered for a cancelled scope | timers and messages dropped at `cancel`; `post`/`after` refused after | unit tests; checked on every delivery in the invariant test |
| A scope cannot close with work inside it | `close_scope` checks inner scopes, timers, queue and notice | unit tests |
| Timer order and exact expiry | `Deadline` on a deterministic `TestClock` | unit tests at the boundary millisecond |

These are tested properties of this implementation, not theorems. Nothing here is proved, and
the safety core's §11 obligations remain open.

## 5. What C1 does not establish

- **Deadlock freedom in general.** The loop takes no locks and blocks in one place for a bounded
  time, so the loop itself cannot wait forever on itself. A program can still wait forever on a
  peer, by re-arming timers indefinitely or by a protocol that never completes. That is liveness
  of the application's protocol, and it is not claimed.
- **Freedom from logical races.** The order of I/O events depends on the environment; two
  handlers can still interleave in an order the program did not expect.
- **Fairness or responsiveness.** A long handler delays every other event. Timers come before
  messages, so a flood of due timers (at most 1,024) delays messages, and the reverse cannot
  happen.
- **Type-level guarantees.** Scope and timer ids are integers, and the rules are checked at run
  time. A program can, for example, post to a scope it should not own. Linear scope handles
  (`linear struct`, K1.1) are the next step (§7).
- **Anything about threads.** The day Capstan gains a second thread, a `Watch` must not be
  shared between them; C1 makes no claim about that case.

## 6. Interface for the network lane

Sockets need a readiness wait over several descriptors (the socket(s) and the Wayland
connection) bounded by a deadline: `poll(2)` with a timeout from `Deadline.wait_ms` or
`Watch.wait_ms`. The proposed shape, for lane `net` to own:

- a host builtin that waits for readiness on a fixed, bounded set of handles (for example at
  most 64), with a timeout in 0 .. 60,000 ms, returning per-handle readiness or a timeout;
- the program turns each readiness result into a `post` (or handles it at once), then drains
  `next()`.

Watch needs nothing more from `net`. C1's tests simulate readiness by posting.

## 7. Next slices

1. **C2: linear scope handles.** Make scope ownership a `linear struct` so that a scope that is
   neither closed nor handed on does not compile (K1.1 already enforces exactly-once release).
2. **C3: multi-descriptor readiness** with lane `net`, and a Shroud window running on a Watch.
3. **C4: the deterministic task machine** (safety core §12 step 4): tasks as resumable state
   machines driven by the Watch, with scopes as task scopes. This is still single-threaded, and
   it is where the §11 model and proofs start.
4. **Threads only after** the ownership predicates and their proofs exist (safety core §12
   steps 2, 3 and 7).
