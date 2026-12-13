# C runtime and C backend: v0.4 performance work

**Status:** implemented on `lane/runtime/perf-v04`, item by item, in the order below.
**Scope:** the C runtime (`runtime/capstan_rt.h`), the C backend's code generation and range
prover, and the benchmark gate (`bench/run.sh`). The native backend is out of scope except for
the gate (section 7).
**Source:** the benchmark study of 10 December 2026 on `main` 7d822f19, which found the C backend
at 0.89× (alloc), 1.57× (calls), 3.23× (arrays) and 2.39× (strings) of hand-written C by
instruction count, against a target of 1.2×.

Every measurement here is an instruction count (Ir) from `valgrind --tool=cachegrind
--cache-sim=no` on the x86-64 cloud machine (GCC 13.3, `cc -O2 -std=gnu11`, as `bench/run.sh`
builds), because wall time on that shared machine is noisy. The C reference is
`cc -O2 bench/<name>.c`.

## Summary (C backend, instruction counts, after merging `main` with #1061)

| benchmark | main 7d822f19 | this branch | ratio to C, before → after |
|---|---|---|---|
| alloc | 1,041 M | 1,041 M | 0.89 → 0.89 |
| arrays | 232 M (push-filled) | 72 M (`new List<bool>(n + 1, false)`) | 3.23 → 1.01 |
| arrays_push (the old program, kept) | 232 M | 205 M | 3.23 → 2.86 |
| calls | 923 M | 739 M (476 M with section 9) | 1.57 → 1.26 (0.81) |
| fib | 5 M | 5 M | 0.02 → 0.02 |
| strings | 3,273 M | 1,906 M (1,498 M with section 9) | 2.39 → 1.39 (1.09) |

Section 9 (`lane/runtime/perf-v04b`, stacked on this branch) follows David's decision of 11
December 2026 (`docs/architecture/NATIVE-OPTIMISATION-TRACK.md`): every benchmark within 1.2× of
C on the C backend. All five are now within it (arrays_push, kept as the old program, is not one
of the five).

Sections are numbered by the items of the task; they were done in the order 1, 3, 4, 2, 5, 7, 6,
8. Each section's table gives the counts at the time of that change.

## 1. SipHash: one clear at the end of the call, not six wipes

### Decision (David, 10 December 2026)

> Replace the six per-variable `cap_wipe` calls in `cap_siphash` with one clear at the end of the
> call, **only** if a test proves it leaves strictly less key material behind than the current
> wipes.

### What was there

Since #203, `cap_siphash` wiped `v0..v3`, `k0` and `k1` with `cap_wipe` before returning. Taking
their addresses forced the whole SipHash state out of registers into memory on every round: half
of the strings benchmark's instructions were in `cap_siphash`, and a third of them were the cost of
the wipes. The wipes also did not do what they were for: they cleared the six variables' stack
slots, but not the registers the state had passed through.

### The test, written first

`test_siphash_residue` in `tests/unit/test_runtime.c`, part of the runtime unit tests (`-O0`,
`-O2`, `-O3` and ASan+UBSan in `tests/run.sh`):

- The hash runs on a thread whose stack is a 256 KiB array the test owns, so every byte anything
  wrote on that stack during the hash can be read afterwards: not just a window below the stack
  pointer, and nothing overwritten by the scanning code.
- Assembly placed directly after the call stores every general and vector register to a global
  (x86-64: 16 + 16, AArch64: 31 + 32; Linux only, elsewhere the stack is checked alone).
- A reference SipHash, run on the main thread after the join, records both key words and every
  value the four state words take (after each assignment, so intermediate rotations count).
- The test counts those words at every byte offset of the thread's stack and of the captured
  registers, for ten hashes (SipHash-1-3 and -2-4; lengths 0, 7, 8, 37, 64), and requires zero.

Two harness artefacts had to be removed before the counts meant anything. A new thread starts with
its creator's registers, and ASan's thread start-up calls through the lazy-binding resolver, which
saves the whole register file on the new stack: the reference's sorted words appeared there. So the
reference now runs after the join, and the test clears the creating thread's caller-saved registers
(with its own assembly, not the runtime's) just before `pthread_create`.

### Results (key or state words found after ten hashes)

| build | current wipes: stack | current wipes: registers | new clear: stack | new clear: registers |
|---|---|---|---|---|
| GCC 13 `-O0` | 0 | 2 | 0 | 0 |
| GCC 13 `-O2` | 0 | 0 | 0 | 0 |
| GCC 13 `-O3` | 0 | 45 | 0 | 0 |
| GCC 13 ASan+UBSan (`-O1`) | 20 | 0 | 0 | 0 |
| Clang 18 `-O0` | 0 | 4 | 0 | 0 |
| Clang 18 `-O2` | 0 | 30 | 0 | 0 |
| Clang 18 `-O3` | 0 | 30 | 0 | 0 |
| **total** | **20** | **111** | **0** | **0** |

The new code leaves nothing in every build measured and never more than the old one; the old one
left key-derived words in six of the seven builds. In GCC `-O2` both leave none, so there it is a
tie rather than strictly less. Clang's ASan runtime is not installed on the measuring machine, and
there is no AArch64 machine available to this lane, so those two were not run (the AArch64 path was
compiled and disassembled with `clang --target=aarch64-linux-gnu`). The test runs in CI on every
platform the runtime unit tests run on.

The test was checked for sensitivity: with the clearing area cut to 16 bytes it finds 20 state
words on the stack at GCC `-O0`; with the register clearing removed it finds 2 to 30 in the
registers in six of the seven builds.

### Design

- `cap_siphash_core` computes the hash. It takes no address, so the state stays in registers. It is
  `noinline` (and `noclone` on GCC) and calls nothing.
- `cap_siphash_clear(h)` runs straight after it at the same stack depth, so its frame lies over the
  core's. It is `noinline` and not instrumented by ASan, whose redzones would leave bytes of its
  frame unwritten. In one `asm volatile` it first zeroes every caller-saved general register and
  every vector register (x86-64: `rax`..`r11`, `xmm0`..`xmm15`; AArch64: `x0`..`x17`, `v0`..`v31`),
  then writes a 256-byte stack area from the zeroed vector register. The core's frame is at most
  128 bytes in every build measured (8 to 48 bytes outside ASan), so the area is twice the largest.
  Registers come first because a first call through the PLT (the fallback's `memset`) goes to the
  resolver, which saves the whole register file on the stack. Callee-saved registers need nothing:
  the core restores the caller's values into them before returning.
- On other architectures (the conservative fallback) only the stack is cleared: `memset` of the
  area followed by an empty `asm` with a memory clobber, so the store cannot be removed.
- `cap_siphash` is a macro, `cap_siphash_clear(cap_siphash_core(...))`, so that no frame between
  the caller and the two functions holds the key: an inline function's parameters are stack slots
  at `-O0`. Its callers load the key from `cap_map_k0` and `cap_map_k1` at the call.

What the clear does not cover: a signal delivered while the core runs saves its registers on the
signal stack, and a debugger or a core dump can read anything. The process-global key itself stays
in `cap_map_k0` and `cap_map_k1` for the life of the process, as before.

### Cost

| strings benchmark | Ir | ratio to C |
|---|---|---|
| six `cap_wipe` calls (main 7d822f19) | 3,273 M | 2.39 |
| one clear, `memset` of 512 bytes (first version, `rep stos`) | 2,523 M | 1.84 |
| one clear, 256 bytes from the vector register (shipped) | 2,451 M | 1.79 |
| no wipe at all (benchmark study's experiment; not a candidate) | 2,206 M | 1.61 |

The clear costs about 60 instructions per hash, against about 270 for the six wipes.

## 2. Map get-then-set: one hash, one probe

`if (let c = freq.get(w)) { freq.set(w, c + 1); } else { freq.set(w, 1); }` compiled to
`cap_map_peek_i` and then `cap_map_set`, and each hashed the key and probed the index: two hashes
and two probes for one update.

### The two designs, and why a probe record

- **A runtime cache of the last probed slot** (a global holding map, key, hash and slot,
  invalidated by any mutation and any collection). Rejected: it is process-global state shared by
  every map, so it must be invalidated correctly from every place that changes any map or runs the
  collector, and it would be wrong the day two threads use maps; a missed invalidation returns a
  stale slot.
- **A probe record the generated code keeps** (chosen). When the generator sees `if (let c =
  m.get(k))` with `m` and `k` plain variables and an `int`/`bool` value type, it declares a
  `CapMapProbe` local and calls `cap_map_peek_i_probe(m, k, &p)`, which records the map, the key
  object, the map's `version`, the hash, the entry's position or (on a miss) the empty index slot
  the probe ended at. A statement `m.set(k, v)` with the same two variables anywhere inside either
  branch becomes `cap_map_set_probe(m, k, v, &p)`.

### Why it cannot return a stale slot

`cap_map_set_probe` uses the record only if all three hold; otherwise it is an ordinary
`cap_map_set`:

1. **Same map object** (`p.map == m`). If the variable was reassigned, or another map is passed, the
   pointers differ. A map cannot be freed and another allocated at its address while the record
   exists: the collector does not move objects and scans the stack conservatively, and the record
   on the stack points at the map.
2. **Same key object** (`p.key == k`). Strings are immutable, so the same object has the same text
   and hash. A different object with equal text falls back (correct, just not faster).
3. **Unchanged version** (`p.version == m->version`). `version` is a field of the map, incremented by
   every operation that moves an entry or an index slot: insertion (`cap_map_insert_h`), removal,
   compaction and re-indexing. A value update leaves it, as it moves nothing. So with the version
   unchanged the entry is where the probe found it, and on a miss the slot it ended at is still
   the first empty one on the key's probe path, which is exactly where an insertion goes. A
   change through any alias, in any function, changes the version.

The generator's matching is therefore only a choice of where to try; it is not trusted for
correctness. The record is also checked as data: the position must be below `used`, and an
insertion uses the slot only if it is in range and still empty, otherwise it searches again. The
map's invariants are checked at the start of `cap_map_set_probe` as at the start of any operation
(section 3).

A plain `cap_map_set` also benefits: its lookup now reports the empty slot on a miss, so the
insertion no longer walks the probe path a second time.

### Tests

- `test_map_probe` (unit): a probe made stale in each way (the key removed, another key inserted
  into the slot, growth and re-indexing, compaction moving the entry, a different key object with
  the same text, a different map) gives the same map as an ordinary set; and 200,000 random
  lookups through probes, with random insertions and removals of the same or other keys in
  between, agree with the same operations through ordinary sets.
- `tests/accept/map_get_then_set.cap`: the same cases in Capstan, plus the map and key variables
  reassigned inside the branch, nested lookups on one map and sets in a loop inside the branch. Its
  output is identical with `main`'s compiler and runtime, under ASan with `CAPSTAN_GC_STRESS=3`,
  and on the native backend (which does not use probes).

| strings benchmark | Ir | ratio to C |
|---|---|---|
| before (after section 4) | 2,430 M | 1.78 |
| after | 1,906 M | 1.39 |

## 3. Map invariants: once per operation

The benchmark study read `cap_map_find_h` as validating the map's invariants on every probe. It did
not: the full structural check already ran once, at the start of the lookup, and every map
operation goes through exactly one lookup. What did repeat was:

- `cap_map_set` checked a subset of the same conditions again after its own lookup, with nothing
  changed in between;
- every probe tested the entry's key for null, loading `keys[pos]` (another cache line) even when
  the kept hashes already ruled the entry out.

Now:

- The start-of-operation check (`cap_map_invariants_hold`) tests every condition it tested before,
  with the range conditions merged into unsigned comparisons (`len <= used <= cap` as unsigned,
  where a negative value is huge, plus `cap >= 0`). Evaluating all conditions without branches was
  tried and was slower (107 instructions a lookup against 95).
- Per probe, the index entry's range is one unsigned comparison (`entry - 1 < used`), and the
  key's null check is made where the key is dereferenced: only when the kept hash matches, before
  the string comparison. No key is ever dereferenced unchecked.
- `CAP_MAP_VERIFY` builds keep the repeated checks too (the subset in `cap_map_set` and the null
  check at every probe); `tests/run.sh` runs the unit tests in that build as well.
- A new unit test, `test_map_invariants_once_per_operation`, breaks each of the 16 invariants on
  its own in an otherwise valid map and requires a lookup, an update and an insertion each to stop;
  with any one condition removed from the check it fails.

| strings benchmark | `cap_map_find_h` Ir | total Ir | ratio to C |
|---|---|---|---|
| before (after section 1) | 398 M | 2,453 M | 1.79 |
| conditions evaluated without branches (rejected) | 428 M | 2,480 M | 1.81 |
| merged short-circuit check, null check at comparison (shipped) | 379 M | 2,430 M | 1.78 |

The remaining cost of the check falls with the number of operations: section 2 turns a
get-then-set into one operation.

## 4. List push: the full check off the fast path

`cap_list_push` and `cap_blist_push` checked every header invariant on every push (`!l || len < 0
|| cap < 0 || len > cap || (cap > 0 && !items)`) and then `len == cap`: seven tests before the
store. The store needs exactly four facts: the list is present, `0 <= len`, `len < cap` (which with
the first implies `cap > 0`), and the storage is present (it holds `cap` elements). The fast path,
inline, tests those four and stores. Everything else goes to `cap_list_push_slow` /
`cap_blist_push_slow` (out of line, marked cold): the same full check as before, then growth. So a
header that fails any invariant still stops the program before anything is written; only the
order of the tests changed. A new unit test, `test_list_push_checks`, pushes through five corrupt
headers on each list kind (negative length, negative capacity, length beyond capacity, both
negative so that `len < cap` holds as unsigned, storage missing) and requires each to stop.

| benchmark | before (after section 3) | after | ratio to C |
|---|---|---|---|
| arrays | 232 M | 205 M | 3.23 → 2.86 |
| alloc, calls, fib, strings | unchanged (1,041 M; 923 M; 5 M; 2,430 M) | unchanged | |

## 5. A sized, filled list constructor

The arrays benchmark compared unlike programs: the C reference gets its 5,000,001-byte array
zeroed by `calloc`, and the Capstan version pushed `false` 5,000,001 times (half its
instructions). The language had no way to make a list at a given size.

### The construct

`new List<T>(n, v)`: a new list of `n` elements, each `v`. Lists are stable core, so the change
is specified in `spec/` (§6.7; §13.4 constraints and semantics; the grammar's `new-expression`;
Annex B's `CWE-789` row; two examples) and in `docs/SPEC.md`:

- `n` is an `int`, `v` is assignable to `T`; `n` is evaluated before `v`.
- A negative `n`, or one beyond the implementation's limit on one list (§14.6), stops the
  program with `CWE-789`, the identifier that growth beyond the limit already has. *Decision to
  confirm (David):* a negative size uses `CWE-789` rather than a new identifier.
- For a reference type every element refers to the same object (`v` is evaluated once).
- `new Map<T>(...)` with arguments is refused.
- The limit on `n` is 2^44 for every element type in the C runtime (`CAP_LIST_FILL_MAX`), the
  native runtime and stage 0, recorded in Annex C.2 (review rv32: the C runtime first used its
  general per-list limit, 2^45 words or 2^48 booleans, so `n = 2^44 + 1` stopped with CWE-789
  on native and stage 0 but tried to allocate on C). A size within the limit that the heap
  cannot hold stops with CWE-400 on all three; stage 0, which has no heap limit, turns Python's
  `MemoryError` into that stop. `tests/runtime/list_filled_limit_over.cap` (booleans),
  `list_filled_limit_over_int.cap` (packed integers) and `list_filled_limit_at.cap` (2^44 with a
  32 MiB heap) check the boundary on the C backend, the native backend and stage 0.

Implemented in the parser; the checker (type checking and monomorphisation now visit the two
operands); the C backend (`cap_list_new_filled`, `cap_blist_new_filled`: one allocation at the
final size, and no stores when `v` is zero, as the collector's storage is zeroed); the native
backend (`rt_list_new_filled` in `lib/native/rt.cap`, which pushes in a loop: native speed is out
of scope); and stage 0 (`bootstrap/capstan0.py`). The CCAM aggregate model accepts only the empty
form, so the new form is refused there rather than mis-modelled.

Tests: `tests/accept/list_filled.cap` (booleans, integers, strings, a struct shared by every
element, length 0, evaluation order, 100,000 elements; the same output from the C backend, ASan
with GC stress, the native backend and stage 0); `tests/runtime/list_filled_negative.cap` and
`list_filled_too_large.cap` (both backends and stage 0 stop with `CWE-789`); three reject tests;
`spec/examples/expr_list_filled.cap` and `stop_list_size.cap`. The spec grammar, example, site,
signature and coverage tests pass.

### The benchmark

`bench/arrays.cap` now makes its list with `new List<bool>(n + 1, false)`, like for like with the
C reference. The push-filled program is kept as `bench/arrays_push.cap`, with the same C program
as its reference (`bench/arrays_push.c`), so the cost of `push` stays measured and gated.

| benchmark | Ir | C Ir | ratio to C |
|---|---|---|---|
| arrays, push-filled (after section 4) | 205 M | 72 M | 2.86 |
| arrays, `new List<bool>(n + 1, false)` | 72 M | 72 M | 1.01 |
| arrays_push (kept) | 205 M | 72 M | 2.86 |

## 6. The benchmark gate runs the native backend too

`bench/run.sh` (run by `tests/run.sh --full`) gated only the C backend, at 5× C by wall time.
It now also builds every benchmark with the native backend (Linux x86-64 only; `NATIVE=0`
skips it), requires the same output as the C reference, and gates each benchmark at its own
limit. The native backend is 3 to 14 times slower than C by instruction count, so one shared
limit would either fail today or catch nothing. Each limit is 1.5 times the worst wall-time ratio
of two runs on 10 December 2026, rounded up to a half: the limits catch regressions and are not
targets. A benchmark without a limit fails the gate, so a new benchmark must have one measured.
The C backend's limit is unchanged.

| benchmark | native Ir (ratio to C) | native wall ratio, run 1 / run 2 | limit |
|---|---|---|---|
| alloc | 8,174 M (6.97) | 4.36 / 4.49 | 7.0 |
| arrays | 1,029 M (14.30) | 5.26 / 4.13 | 8.0 |
| arrays_push | 1,029 M (14.30) | 5.41 / 5.96 | 9.0 |
| calls | 2,351 M (4.01) | 4.93 / 5.22 | 8.0 |
| fib | 1,018 M (3.39) | 4.36 / 4.57 | 7.0 |
| strings | 18,391 M (13.46) | 11.90 / 12.93 | 20.0 |

Wall ratios are lower than Ir ratios because the C programs' time includes start-up and page
faults that both pay. The machine's load average was about 7 throughout, so these are noisy; a
limit should be lowered when a quiet machine, or the native backend's progress, allows it, and
never raised to make a run pass. `arrays` and `arrays_push` cost the same natively because
`rt_list_new_filled` pushes in a loop.

**Superseded on 13 December 2026:** the native gate now compares instruction counts, not wall
times, against limits that may only go down (`bench/native-limits.tsv`;
`docs/architecture/NATIVE-OPTIMISATION-TRACK.md`). `rt_list_new_filled` now allocates once.

## 7. Range prover: facts linking an index to a list's length

The prover (`compiler/ranges.cap`) knew only intervals of fixed variables and the syntactic fact
`i < xs.len()` from a condition, so the sieve's `composite[p]` and `composite[m] = true` (with `p
<= n`, `m <= n` and a list of `n + 1` elements) kept their checks. Two kinds of fact are added:

- **Length from construction.** At `List<T> s = new List<T>(size, v)`, with `s` never assigned,
  the prover records `s.len() >= x + c` when `size` is `x`, `x + c` or `x - c` for a fixed variable
  `x` and a literal `c` (|c| ≤ 2^32), and `s.len() >= lo` when the size's range has a positive
  lower bound `lo`. It does so only if nothing in the rest of the block that declares `s` may
  shrink a list: no `pop`, `remove_at` or `clear` on any list (it may be an alias), no call to
  user code, closures included (they are calls of generated `$apply` functions), no struct or
  enum method. `s` is in scope only in that block, so nothing that runs while the fact is in
  force can make `s` shorter, and `x`, being fixed, still has the value it had at construction.
- **Index relative to a variable.** Where a condition between fixed variables is known to hold
  (as interval facts are learnt: loop conditions, `if` branches, the rest of a block after an
  exiting `if`), `i <= x`, `i < x`, `i < x + c`, `x >= i` and so on are recorded as
  `i <= x + off`.

An index `i` (fixed, with a non-negative lower bound, as before) into `s` is then proved if
`i <= x + off` with `off < c` (so `i <= x + c - 1 < s.len()`), or if the smallest value of `x + c`,
or the numeric minimum length, is above `i`'s largest value. The comparisons are exact, and no
saturated value can produce a proof (a saturated sum is never strictly above an interval bound
it could exceed only by saturating). The new fact lists are saved and restored as copies at
every snapshot (the existing index facts are restored by count, which is not safe if a fact was
removed from the middle in between).

Soundness tests:

- `tests/accept/ranges_list_length.cap` (`expect-proved: 24`): six accesses that must be proved
  (relational with a length of unknown range, a constant size, `x + 1`, `x - 1`) and five that
  must keep their checks: an index bounded only through `i + 1 <= m`; a list popped later in its
  block; a call to user code later in the block; a size held in an assigned variable; a list
  built by push. The output is the same with `--keep-checks` and under stage 0.
- `tests/runtime/ranges_list_length_edge.cap`: an index running to `m` against a size `m`
  (`off = c`) keeps its check and stops with `CWE-787`. With the rule loosened to `off <= c` the
  write is proved and the program runs past the end without stopping, so this test fails: it
  guards the rule.
- The existing `expect-proved` tests keep their counts (8, 14, 50, 1).

Effect on the sieve: both accesses are now `_proved` in the generated C. Instruction counts:

| `bench/arrays.cap` generated C, compiled with | checks kept | proved |
|---|---|---|
| GCC 13 `-O2` (as `bench/run.sh`) | 72.4 M | 72.4 M |
| Clang 18 `-O2` | 93.6 M | 93.6 M |
| GCC 13 `-O1` | 121.4 M | 89.0 M |

GCC and Clang at `-O2` already remove these two checks themselves once `cap_blist_new_filled`
is inlined (they see the length), so the gain shows only where the C compiler does not; the
native backend, which does not yet use the range analysis, will need these facts when it does.

Not done: a length established by a loop (`for (i = 0; i <= n; i++) xs.push(...)` giving
`xs.len() == n + 1`), which `bench/arrays_push.cap` would need. It requires proving that the loop
body pushes exactly once per iteration on every path and that the loop ran to completion; the
construction form covers the benchmark, so it is left for later.

## 8. Calls: parameter ranges across calls (David, 10 December 2026: stays in v0.4)

`bench/calls.cap` kept five overflow checks per call (`hi - lo` twice, `lo + mid`, the final `+`,
and `i * 7 + 3` in `leaf`). The prover already derived parameter ranges from every call site,
iterated to a fixpoint with widening (`note_call`, `grow`, `enter_body`). What it lacked:

1. **The midpoint.** Interval arithmetic treats the two `lo`s in `lo + (hi - lo) / 2` as
   independent, so with `lo, hi` in `[0, 2^48]` the midpoint got a negative lower bound, the
   recursive call `split_sum(lo, mid)` widened `hi` to `I64_MIN`, and every check was lost. New rule
   (`midpoint`): for a fixed `x`, any `y` and a literal `k >= 1`, `x + (y - x) / k` (either operand
   order) lies between `x` and `y`. With `d = y - x` exact (or the program stopped), `d / k`
   truncates toward zero, has `d`'s sign and `|d / k| <= |d|`, so `x + d / k` is between `x` and
   `y`; `x` being fixed, both reads give the same value.
2. **Division by a positive divisor of a dividend that may be negative** was `full()`. Truncating
   division by `b > 0` is non-decreasing in the dividend and, for a fixed dividend, moves toward
   zero as `b` grows, so the extremes are at the four corners; none overflows. The range property
   test (`tests/unit/ranges_props.py`, 837,936 interval operations against exact arithmetic) still
   finds every operation sound.
3. **Who may receive caller-derived facts.** A function reachable other than by the calls the
   compiler sees gets none (and is taken to run): an exported function or method
   (`binding_id == EXPORTED`), and anything the compiler made or instantiated, whose name has `$`
   (generic instances, interface implementations and dispatchers, closures). A top-level function
   cannot be a value (only closures are, §6.10), so a call to it from a closure is a call the
   compiler sees, with the closure's parameter as any value.

Tests: `tests/accept/ranges_callers.cap` (`expect-proved: 10`): a private function called with
0..9 is proved; the same body exported, a generic instance, and a function called only from a
closure keep their checks although every call passes small values; the binary split is proved
except its final `+`; a midpoint of an assigned variable keeps its checks. Removing either
exclusion changes the count and fails the test. `tests/runtime/ranges_callers_overflow.cap`: a
private function with one caller passing 0..4 and another passing `2^62` keeps its check and
stops (`CWE-190`), on the C backend and stage 0. All other `expect-proved` counts are unchanged.

| calls benchmark | Ir | ratio to C |
|---|---|---|
| before | 923 M | 1.57 |
| after (four of the five checks proved) | 739 M | 1.26 |
| every check removed (benchmark study's experiment, not sound) | 476 M | 0.81 |

Not done here (done in section 9): the final `split_sum(lo, mid) + split_sum(mid, hi)`. Bounding it needs a range for the
function's result, and the result of a recursive sum grows with the depth; an interval fixpoint
widens it to any value. It would need a bound such as "the result is at most 10 × (hi - lo)",
which is a relational invariant this prover does not have. The study found that the gain is
largely all-or-nothing for GCC (any reachable stop prevents its recursion-to-loop rewrite), which
is why the remaining check still costs most of the gap.

## 9. The last two benchmarks (David, 11 December 2026: within 1.2× of C, in v0.4)

Stacked on `lane/runtime/perf-v04` as `lane/runtime/perf-v04b`. Counts are Ir from cachegrind as
above; C is 587 M (calls) and 1,372 M (strings).

| benchmark | before | after | ratio to C, before → after |
|---|---|---|---|
| calls | 739 M | 476 M | 1.26 → 0.81 |
| strings | 1,906 M | 1,498 M | 1.39 → 1.09 |

### 9.1 Function results (calls)

The prover (`compiler/ranges.cap`, "function results") now finds two facts about the result of
each function that receives parameter facts (not exported, no `$` in its name: the eligibility of
section 8), with an `int` result:

- **R(f), an interval** holding every value `f` returns: the union of the ranges of its `return`
  expressions. A call's range is R(f); `digit(x) * 1000` with `int digit(int i) { return i % 10; }`
  is proved.
- **U(f), a proportional bound.** An interval alone cannot bound a recursive sum: each level adds
  the result to itself, and a fixpoint widens it to any value (this is what section 8 left). U(f)
  names two `int` parameters `a` and `b` and a range `[kl, kh]` with `kl <= 0 <= kh`, and says: every
  call to `f` that returns has `d = b - a >= 1` and a result in `[kl * d, kh * d]`. It holds if
  every `return e` in `f` is one of:
  - a **telescoping sum**: `e` is a `+` of calls to `f` itself whose arguments in positions `a` and
    `b` are fixed variables, with the sum of `(arg_b - arg_a)` over the calls exactly `b - a` (checked
    as an equality of multisets of names: `sum(arg_b) + a == sum(arg_a) + b`). For `split_sum(lo,
    mid) + split_sum(mid, hi)`, `(mid - lo) + (hi - mid) = hi - lo`. Each call returned, so it had
    `d_i >= 1` and a result in `[kl * d_i, kh * d_i]`; the sum is in `[kl * d, kh * d]`, and `d`, a
    sum of at least one `d_i`, is at least 1. No arithmetic is done on `d`: the identity is exact.
  - a **base case**: `b - a >= 1` is known where the return is (a relational fact `a <= b - 1`, now
    also learnt from a condition `x - y op c` between fixed variables: `hi - lo == 1` gives `lo <= hi
    - 1` and `hi <= lo + 1`; the subtraction was exact or the program stopped), and `e`'s range lies
    in `[kl, kh]`, which is then `kl * d <= kl <= e <= kh <= kh * d`.

  At a call, `d <= dmax`, the largest `arg_b` less the smallest `arg_a`, so the result is in
  `[kl * dmax, kh * dmax]` (a saturating product only loosens it), intersected with R(f).

For `bench/calls.cap`, leaf's result is in 0..10 (R), so U(split_sum) is `[0, 10]` per unit of
`hi - lo`; `hi - lo` is at most 2^48 (section 8's parameter facts), each recursive result is at
most 10 × 2^48, and their sum fits: the last check is proved and GCC turns the recursion into its
loop form, as in the benchmark study's unsound experiment (476 M there too).

**Why it is sound.** R and U are assumptions made by the collection passes, like the parameter
facts S, and checked by them: each `return` in code that may run records its range into R and, for
U, which pairs `(a, b)` it allows and its range for `[kl, kh]`. They are used only once a pass, run
under exactly the assumptions, records nothing else (`settle_results`, `same_facts`). Then they
hold by induction on the order of events in any run: the first call outside S, or return outside R
or U, would have been computed from earlier events, all inside the assumptions, which the pass's
over-approximation covers. R and U, unlike S, start from "any value" and are replaced by what each
pass records (a bound that grows is widened), so an early pass that did not yet know a callee's
result does not stick. If they do not settle within `MAX_ROUNDS` passes, the passes are run again
without them, exactly as before, so parameter facts are never lost to them.

**Contract considered and not used.** A checked `returns in lo..hi` contract was the alternative if
inference could not prove the sum. It is not needed, and would not have helped this benchmark: a
check at every return is a reachable stop at every call, the same cost as the overflow check it
replaces, and (as the study found) any reachable stop keeps GCC from rewriting the recursion. No
language surface changes.

Tests:

- `tests/accept/ranges_results.cap` (`expect-proved: 29`): the binary split's final `+` proved;
  kept where the result can be large or the rule does not apply: a base case that returns a
  parameter (`grow`), three parts whose differences add up to more than `hi - lo` (`thrice`, which
  grows as 3^depth), mutual recursion (`even_sum`/`odd_sum`), a base case with only `hi - lo <= 1`
  known (`loose`), and an exported function. Same output with `--keep-checks`.
- `tests/runtime/ranges_results_overflow.cap`: the base case returns a parameter; `grow(2^62,
  2^62 + 4)` adds four values near 2^62 and stops with CWE-190 (C backend and stage 0).
- `tests/accept/ranges_callers.cap` keeps its count (10): its leaf returns up to 7 × 2^48 + 3, so
  the bound times `hi - lo` saturates and the final `+` stays checked. Its comment now says so.
- Every other `expect-proved` count is unchanged.

### 9.2 One allocation for `text + int_to_str(n)` (strings)

Callgrind on `bench/strings.cap` (1,906 M) put 19% in the allocator and 6% in collection, for two
strings per iteration: the digits of `int_to_str(i % 5003)` and the concatenation `"w" + ...`. The C
backend now compiles `text + int_to_str(n)` (the builtin, exactly that shape) to
`cap_str_concat_int(text, n, loc)`, which writes the digits into a buffer on the stack and allocates
the result once. The checks are those of the two-step form: the operand's validity, the length sum
(`cap_add`), and the allocation size. The left operand is still evaluated before the number. The
native backend and stage 0 are unchanged (same results). Test: `tests/accept/concat_int_fused.cap`
(zero, negative, the smallest and largest ints, an empty left side, evaluation order).

| strings | Ir |
|---|---|
| before | 1,906 M |
| fused concatenation | 1,498 M (1.09× C) |

**Not done, because they did not help this benchmark:**

- **Substring views** (a slice sharing its parent's bytes): `bench/strings.cap` makes no
  substrings. A view would also need a parent pointer stored into a heap object, which the
  generational collector's write barriers would have to cover, and a rule for secret pages (a view
  must never outlive or copy out of a secret string). Left for when a benchmark or program needs it.
- **Caching a string's SipHash in the string**: each key here is a fresh string, hashed once per
  iteration (the get-then-set of section 2 already reuses the hash), so a cache is never hit. It
  would also add a field to every string. SipHash stays, keyed per process.

