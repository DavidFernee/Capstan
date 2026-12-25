# Generational collection (v0.4)

Status: design for `lane/runtime/generational-gc`. It refines the proposed design in
`docs/DESIGN-MAP.md` §4 (v0.4) and says what each backend does. Nothing here is a proof;
the last section lists what is checked, by what, and what is still owed.

Governing rule: a missed write barrier lets the collector free an object that is still
reachable, which is a use after free (CWE-416). Every part of this design is therefore
arranged so that the barrier rule is simple enough to check mechanically, and so that a
mistake is caught by a test mode that compares every minor collection with a full one.

## 1. Generations by sticky mark bits

Both collectors stay non-moving mark-sweep collectors. An object's generation is its mark:

- **young**: allocated since the last collection; its mark is clear;
- **old**: survived a collection; its mark stays set ("sticky") until the next *full*
  collection clears every mark.

A **full collection** is today's collection: clear every mark, mark from the roots, sweep.
A **minor collection** does not clear the marks. It marks from the roots and from the
*remembered* old objects (section 2); marking stops at any object already marked, so old
objects are neither traced nor freed, and only young objects reachable from the roots or
from a remembered object are marked. The sweep frees exactly the allocated objects whose mark
is clear, which after a minor are the unreached young ones. Every young survivor keeps its
new mark and so is promoted: **after any collection there are no young objects**.

Old objects that die stay allocated (floating garbage) until the next full collection.

## 2. The write barrier and the invariant

**Invariant (I).** At the start of every minor collection, every old object that holds the
address of a young object is *remembered*: on a dirty card, or in the store log not yet
transferred to the cards.

Why (I) holds:

1. Immediately after any collection there are no young objects (section 1), and the
   remembered set is emptied, so (I) holds trivially.
2. Between collections an object's generation does not change: marks are only set and
   cleared by a collection, and a new object is young.
3. So an old object can come to hold the address of a young object only by a **store into
   it** after the last collection.
4. **Barrier rule.** After every store into a scanned (non-atomic) heap object `o`, the
   mutator records `o` (the barrier) **before anything that can allocate**. A collection
   starts only inside an allocation, so every store made since the last collection has been
   recorded by the time the next one starts.

The barrier runs *after* the store, not before: in `o.f = make()`, a collection inside
`make()` may promote `o`, and a barrier made before it would have been emptied by that
collection.

The barrier follows **each** store, on the same object, before the next call that can
allocate, not once at the end of a helper: `cap_map_set` stores into the key and value
arrays and then grows the index, which allocates, so its barriers sit between the stores and
that call (review rv24 B5). An early return after a store needs its own barrier.

**Fresh objects (C backend only).** A store into an object allocated with no allocation in
between is a store into a young object, which a minor collection traces in full if it is
reachable. The C code generator uses this for construction only, and arranges it explicitly:
a struct or enum literal evaluates all its field expressions first, then allocates, then
stores them (section 4). The native generator now does the same (fields onto the stack,
then the block), but it keeps the barrier on every literal store all the same: it has no
fresh exemption (rv24 B2), and the barrier's first test fails at once on a young block.
Evaluating first matters for more than the barrier: a literal allocated first and promoted
by a collection inside its own field expressions would, once stored into, keep every young
object it holds alive until the next full collection, and on the allocation benchmark that
nepotism cost half again the instructions of a full-only run. Any store into an object
after a possible allocation gets a barrier.

**Stores into pointer-free and secret objects need no barrier**: the collector never scans
those objects, so what they hold is never a reference. The exemption is decided by the
**destination**, never by the stored value: storing a pointer *to* a fresh pointer-free or
secret object into a scanned object (a boolean list's or map's header taking new storage,
`cap_os_random_bytes` giving a list secret storage) needs a barrier like any other store
(rv24 B4).

### Cards are objects

A "card" here is one object: a dirty byte per slot of a small-object page and a dirty flag
per large object, kept beside the existing allocation and mark bytes. A minor collection
scans each dirty old object whole. Object granularity is chosen for the soundness argument:
a store or `memmove` anywhere inside `o` is covered by recording `o` (or any address inside
it), and there is no second rule for ranges or for moves that cross card boundaries. The
cost is rescanning a large array whole when one element changes; that is measured, not
assumed.

### The store log

The barrier itself does not look the object up. It appends the address to a per-heap store
log (a sequential store buffer of 1,024 entries), skipping the append when the address is the
one recorded last. When the log fills, and at the start of every collection, the log is
transferred: each address is looked up (as marking looks up a word), and if it lies in an
old scanned object that object's card is set. Addresses of young objects, pointer-free
objects or no object are dropped.

The "last address" filter is reset whenever the log is emptied. Without the reset, a store
into the object recorded last before a collection would be filtered out after it, and the
store would go unrecorded: this is exactly the kind of mistake the verification mode is for.

## 3. When a collection is minor or full

- A collection is full when generational collection is disabled (`CAPSTAN_GC_GEN=0`), when
  eight minors have run since the last full collection, when the bytes held by old objects
  have grown since the last full collection by a quarter of max(L, M) (L and M below; a
  quarter of L alone made a program with 112 live bytes collect fully after 32 more had
  been promoted, and the runtime unit test of minor collections failed under the
  sanitizers), in C when the heap has grown by more than M since the last full collection
  left it (below), when more than an eighth of the heap limit is in use, and whenever the heap limit is near
  (the paths that collect because an allocation would exceed `CAPSTAN_MAX_HEAP` always
  collect fully, so floating garbage never causes an out-of-memory stop that a full
  collection would have avoided).
- A collection started by an allocation is also full when the old generation (O, the bytes
  marked at the last collection, old garbage included) and the size of that allocation
  together would pass the budget B below. The size is the block size: in C the bytes
  requested (`cap_gc_full_for(h, n)` in `cap_gc_alloc`), in the native backend the whole
  block, header included (`size` in `rt_gc_alloc`). The heap peaks just after such a collection, while it
  holds the new block, and only a full collection brings it down there to what a full-only
  collector would hold. On the 4 MiB PNG workload (`tests/shroud/check_png_budget.py`) the
  collection started by a list's growth to a 32 MiB buffer was otherwise a minor one that
  kept 4 MiB of old garbage, and the heap then peaked 4 MiB above the full-only figure.
- Otherwise it is minor. After a full collection the next comes, as before, after as much new
  allocation as is live (at least M = 8 MiB in C, 4 MiB native). With L the live size at that
  full collection, a full-only collector lets the heap reach **B = L + max(L, M)** before it
  collects again. After a minor collection the old generation already holds O of that
  budget, so the next collection comes after B − O more allocation, and after no less than M
  (native: nor after more than half the room left below the limit, as before). The young
  generation shrinks as the old one grows. It used to stay at L, so that the survivors
  promoted by one minor could take the heap to about 3.25 L before the old-growth rule
  forced a full collection; on the PNG workload that cost 17 MiB of peak heap (section 8).
- **Peak bound.** Write b = max(L, M), so B = L + b. A minor collection starts only with
  O ≤ L + b/4 (otherwise it is full), and the young generation T before it was
  max(B − O_prev, M), where O_prev is the old generation the collection before left. So
  after it O ≤ max(B, L + b/4 + M), and until the next collection the heap holds at most
  O + max(B − O, M) = max(B, O + M) ≤ max(B + M, L + b/4 + 2M), which is at most
  **B + 5M/4** (the worst case is L = M). Example (rv38): L = M = 8 MiB, B = 16 MiB; a minor
  leaves O = 10 MiB, the next young generation is M, the next minor (O = 10 is not above
  L + b/4 = 10) leaves O = 18 MiB, and the heap reaches 26 MiB. When B − O ≥ M the heap
  stays within B, the full-only figure. The block whose allocation starts a collection
  comes on top, as it does for a full-only collector. B + M would hold if a minor that
  left B − O < M made the next collection full, but for a program whose live size is under
  M that is every minor that promotes anything (B − O = L + M − O), so small programs
  would alternate minor and full collections again, as they did with the old-growth rule
  measured against L; the bound is stated as it is instead. For a program whose live size
  stays under M (the benchmarks below) the young generation is M after every collection,
  as before. For a program whose live size stays under M (the benchmarks below)
  the young generation is M after every collection, as before. Fragmentation is
  not bounded by any of this: no non-moving collector bounds it, and in the native backend,
  whose peak is the highest address the bump pointer reaches, it decides whether a large
  block fits in a hole or extends the heap. Above an eighth of the heap limit every
  collection is full, so near the limit the collector behaves as the full-only one, and
  `tests/run.sh` checks on both backends that the compiler, which fits within the peak heap
  of its full-only self-compilation, still fits there with generations on. This is a test,
  not a guarantee: the heap's fragmentation before the eighth mark depends on the history.
  With the rule at half the C compiler did not fit at exactly its full-only peak (it did at
  102% of it). With it at a quarter, #1074's compiler stopped with the limit exceeded on
  CI at its full-only peak of 75.4 MB, though it fitted locally: above the quarter mark
  every collection was full, so the minor collections made below it (heap under 19 MB)
  were the only difference from the full-only run, and the page layout they left decided
  it. At an eighth the compiler's second collection is already above the mark, so under a
  limit of its full-only peak it collects exactly as the full-only collector does (35 full
  collections, the same peak, measured locally).
  The rule applies under the default limit as well (in C, three quarters of physical memory;
  `CAPSTAN_MAX_HEAP` replaces it): above an eighth of it every collection is full, which
  on an ordinary machine only a program with a heap of gigabytes reaches.
- **Heap growth (C).** The budget counts bytes allocated; the heap that `CAPSTAN_MAX_HEAP`
  limits and `peak_heap` reports counts pages and large objects, and a page added is not
  given back while the program runs. Old garbage holds slots that a full collection would
  let the young generation reuse, so minors can add pages that a full-only collector never
  needs: on #1074's self-compilation the generational peak was 89.0 MB against 78.7 MB
  full-only, with the heap growing by 12.5 MB between two full collections while the bytes
  stayed within B. A collection is therefore full when the heap has grown by more than M
  since the last full collection left it. This is a heuristic, not a bound on pages: the
  check runs only when a collection starts, so it limits to M the page growth that minor
  collections may leave before the next collection is made full, and the heap can still
  reach heap_at_full + M plus the pages of one young generation (82.4 MB on that workload).
  The native backend has no such rule yet (#1102): its peak is the bump pointer's extent,
  and recording that extent at each full collection needs a fixed word of its own.
- No program is stopped for exhaustion after only a minor collection: every path that would
  report the heap limit exceeded or out of memory runs a full collection first and decides
  on what is left after it (rv24 L3; in the native allocator the `collected` flag must not
  let a minor stand in for that full collection).
- Nor for memory the collector only keeps (C). A full collection keeps up to twice the live
  size in empty pages for reuse (the spare reserve), counted in the heap until they are
  released. After the full collection a limit starts, an allocation that would still pass
  the limit first releases spares, oldest first, until it fits (`cap_gc_release_spares_for`).
  Both allocation paths need it: a large object cannot use spare pages at all, and a new
  small-object page is taken from the end of the spare list, where the sweep appends the
  pages it releases when the live size falls, so older unreleased spares, still counted,
  can sit before them. A released spare is charged again when it is reused, so the counted
  heap still holds the limit. Released means `madvise`: on Linux (`MADV_DONTNEED`) the
  memory goes back at once and the page reads as zeros; on macOS (`MADV_FREE`) it is only
  reclaimable, staying resident with its old contents until the system needs the memory.
  Either way it holds no program data (the sweep cleared or wiped every slot; only
  free-list links remain), and the limit is on the counted heap, not the resident size.
  Without this the compiler's self-compilation under a limit of its own full-only peak
  stopped with CWE-400 now and then on CI; reproduced locally, it stopped at its final 3.5
  MB allocation (the C text) with 486 empty pages (31.9 MB) held. The full-only run itself
  varies: the stack is scanned conservatively, and what a stale word keeps alive depends on
  the address layout (with ASLR off every run of the self-compilation collects identically;
  with it on, a quarter to a half of the runs differ by up to a few kilobytes of live data
  at some collection). A run whose collections moved needed a collection at the limit, which
  could then free nothing the limit counted. Shifting each collection by under 8 KB stopped
  36 of 108 runs at a measured peak before the change and none of 120 after it.
- Only a full collection clears marks. Every path that cleared a mark as part of sweeping
  (the C all-marked page shortcut, the per-slot clear, secret pages, large objects; the
  native sweep's `hdr - 1` and `rt_sweep_quarantine`) keeps it now (rv24 L6).
- The constants: `CAP_GC_FULL_EVERY` / `RT_FULL_EVERY` = 8 minor collections,
  `CAP_GC_OLD_GROWTH` / `RT_OLD_GROWTH` = 4 (a quarter of max(L, M)), the eighth-of-the-limit rule, the heap-growth rule (C), and in C a store
  log of `CAP_WB_LOG` = 1,024 entries. They trade peak memory against collection work and are
  not part of the language.
- `CAPSTAN_GC_STRESS=N` keeps the same policy, so stress runs exercise minor collections.
- `CAPSTAN_GC_STATS=1` reports minor and full counts separately.

## 4. Where barriers are emitted

### C backend (conservative collector, `runtime/capstan_gc.h`)

The C collector scans objects conservatively, so any word of a scanned object may act as a
reference. The C backend therefore records **every** store into a scanned heap object,
whatever the stored value's type; a store of an integer costs the barrier's one comparison
when it repeats the last object. This keeps the verification mode from reporting an integer
store that only *looks* like a reference, but it does not make the mode exact: a stale word
on the stack or in an old object can alias the address of a reused young slot. A report of
the mode is investigated as a possible missed barrier; the check is never loosened to make a
report go away (rv24 L1).

Ordering: `cap_gc_alloc` begins with a compiler barrier (`asm volatile("" ::: "memory")`), so
the C compiler materialises every store and every log entry made before an allocation before
the collection that allocation may start, even when the allocator is inlined. The barrier
function needs no compiler barrier of its own: between a store and its log entry nothing can
collect, and both are complete at the next allocation's compiler barrier (rv24 L5).

**One emitter.** Every store into a heap object in generated C comes from one function of
`compiler/codegen.cap`, `emit_heap_store`, which always appends the barrier; the only other
heap stores are the fresh-literal initialisations, emitted by one function with plain
temporaries as values. A source lint over `codegen.cap` rejects any other string that emits
`->` followed by an assignment, outside a short allowlist (rv24 structural fix).

- Generated code (`compiler/codegen.cap`):
  - field assignment `o.f = v` and compound assignment `o.f += v`: store, then
    `cap_gc_wb(o)`;
  - struct and enum literals: field expressions are evaluated into temporaries first, then
    the object is allocated and filled, with no barrier (fresh object);
  - authorisation (`authorize`): the policy-arguments record is filled while fresh; the
    grant's `recheck` and `args` fields are set after that record's allocation, so the
    grant gets a barrier;
  - list and map element stores go through runtime helpers (below).
- Runtime (`runtime/capstan_rt.h`): every helper that stores into a scanned heap object
  ends its store with `cap_gc_wb` on that object: list push (element and, on growth, the
  header's new items pointer), set, insert, remove, clear, pop, sort; map set, remove,
  compaction, growth; grant bind; host records. Stores into fresh objects, pointer-free
  objects (strings, boxed integers, hash indexes, boolean lists) and stack or static memory
  are classified as such.
- **Enumeration test** (`tests/gc/barrier_sites.py`):
  (a) runtime helpers: lists every store into memory reached through a pointer in the
  runtime headers (assignments through `->`, `[]` or `*`, and `memcpy`/`memmove`/`memset`
  destinations) and requires each to appear, by function, in the classified inventory
  `tests/gc/barrier_sites.txt` (`cap_list_set_proved` included). A site classified `wb` must
  be followed **in the same basic block**, before any call that can allocate, by `cap_gc_wb`
  on the same pointer. Which functions can allocate is computed transitively from the
  headers' call graph; a call through a function pointer counts as allocating. Other classes
  (`fresh`, `atomic` destination, `null` value, `stack`/`static` memory, collector metadata)
  carry a reason, and `fresh` is checked to have no call between allocation and store.
  (b) generators: the source lint over `codegen.cap` and `native.cap` described above and
  below. (c) generated code: compiles the compiler and the test corpus to C and checks every
  store through `->` is an `emit_heap_store` shape or a fresh initialisation of plain
  temporaries; this only covers shapes the corpus produces, which is why (b) exists.

### Native backend (precise collector, `lib/native/rt.cap`, `compiler/native.cap`)

The native collector knows exactly which words are references, but whether a *store* writes
a reference cannot be decided from the stored value's static type: `rt.cap`'s `RtMap.vals`
is a `List<int>` whose storage is turned into a reference array (`rt_list_set_refs`), so
`m.vals[pos] = v` stores a reference through an `int` element (rv24 B1). The barrier is
therefore decided by **destination**: every store of a word into a heap block, through
generated code, an emitted runtime routine or `rt.cap`, is followed by the barrier, whose
first test (is the block marked?) is the cheap filter. Stores into pointer-free blocks
(strings, atomic arrays) may skip it only where the destination's kind is known statically
to be pointer-free. The one such case in generated code: outside `lib/native/rt.cap`, an
index store into a `List<int>` or `List<bool>`, whose storage is allocated pointer-free (only
`rt.cap` can turn an integer list's storage into references). Generic code is monomorphised
by the checker before code generation, so a `List<T>` instantiated at `int` is such a list
too (tested in `tests/gc/generational.cap`). Were an integer list ever given reference
storage, the unbarriered stores would still be sound, since an integer is never a reference
the program follows, but the verification mode's (I) check could report an integer that
equals a young block's address; such a report is investigated, never filtered.

All such stores come from one emitter in `compiler/native.cap`, `store_heap`, which always
emits the barrier; a source lint rejects any other `store(` into a heap address outside an
allowlist (stack slots, the fixed data words, freshly initialised headers in `emit_alloc`).
`rt_poke`/`rt_set_hword` in `rt.cap` are used only by the collector and allocator on blocks
that are free, being initialised, or being marked; `tests/native/checked_collector.py`
already confines them to named functions and is extended to classify each.

The card is the block header. Bit 0 is the mark; bit 1 means *remembered*. The barrier,
after storing into block `b`, does: if `b`'s header has the mark and not the remembered bit,
set the bit and push `b` on the remembered set. The remembered set lives in the mark stack,
which is otherwise empty between collections; its bound is unchanged because remembered
blocks are old and marking only pushes unmarked blocks, so every block is on the stack at
most once. Consequences for the collector (rv24 B3):

- every reader of a header masks with `~3`, not `~1`, to get the descriptor;
- a minor collection starts from the stack as it stands (no `rt_mark_clear`) and clears bit 1
  of each block as it pops it;
- a full collection first walks the stack clearing bit 1 of every block on it, then clears
  the stack;
- the sweep keeps the mark (no `hdr - 1`) and bit 1 is never set on a block it frees;
- `RT_QUARANTINED` (today 2, which is bit 1) moves to a value that is not a possible header
  and has neither bit 0 nor bit 1 set.

## 5. Verification mode

`CAPSTAN_GC_GEN_VERIFY=1` (both backends) checks every minor collection two ways.

First, invariant (I) itself, before every collection (full ones too, so that a missed
barrier is reported even when the next collection happens to be full): every old scanned object is walked, and
any that holds the address of an allocated young object and is not remembered stops the
program (`write barrier missed: old object refers to a young one`, CWE-416). This catches a
missed barrier even when the young object is also reachable another way (rv24 L2). It is
exact in the native backend; in the C backend the walk is conservative, with the caveat of
section 4.

Second, against a full mark:

1. run the minor mark;
2. save its marks, clear every mark, and run a full mark from the same roots;
3. if any allocated object is marked by the full mark and not by the minor mark, stop with
   `generational collector would free a reachable object [CWE-416 prevented]` (status 101);
4. otherwise restore the minor marks and sweep as the minor would.

The native backend saves the minor's marks in a bitmap reserved at start-up beside the mark
stack (one bit per heap word, like the block-start bitmap), so the check allocates nothing.

The full mark reaches a superset of what any correct minor must keep, so a missed barrier
anywhere that a run exercises shows up as a failure at the next minor collection. The test
suite, the fuzzers and the bootstrap run in this mode with `CAPSTAN_GC_STRESS` so that minor
collections happen often. The mode cannot find a barrier missing from code no test runs;
that is what the enumeration tests of section 4 are for. Fault injection shows the mode
working: for each kind of site (a C runtime helper, a generated field store, a literal, the
native list push, the native map update) a test build with that one barrier removed is run
in verification mode and must stop. Verification runs use `CAPSTAN_GC_STRESS=1` and larger
values on both backends, the bootstrap included.

## 6. Per-heap state

All generational state (generation counters, the store log and its filter, the cards, the
minor/full policy and the verification switch) belongs to the heap record, not to separate
globals, so that per-actor heaps (CONCURRENCY-IMPLEMENTATION-PLAN D2/D10/D15/D29) reuse it
unchanged: an actor's heap is a separate record with its own cards and log, and a barrier
records into the heap of the running actor. In the C runtime the record is `CapHeap`; the
program's own is `cap_gc`, an actor's comes from `cap_heap_open`, the collector's functions take
the heap as a parameter, and the barrier uses the current one, `cap_heap` (one per thread). In the native runtime the heap record is the collector's fixed data words, which
already hold all of its state.

For v0.7 (note only, rv24 L4): with several heaps a barrier must record into the heap that
owns the *object*, not the running actor's, if objects can ever be shared; the C side would
find the heap from the page, and the native heap record needs an indirection from the fixed
words to a per-heap record.

## 7. Evidence and what is owed

| Claim | Evidence | Status |
|---|---|---|
| No minor frees an object a full mark reaches, and (I) holds, on the runs tested | `CAPSTAN_GC_GEN_VERIFY=1` on the GC programs (stress 1, 3, 50), the compiler's self-compilation on both backends, and the suite (section 8) | test |
| The verification mode catches a missing barrier | `tests/gc/gen_verify.py` (C: generated field store, list set, list growth, map update; -O0, -O3, -O3 -flto), `tests/gc/gen_verify_native.py` (native: field assignment, index store and map update, list push element and growth), `tests/unit/test_runtime.c` (sole-path and also-rooted cases) | test |
| Every runtime store site is barriered or classified | `tests/gc/barrier_sites.py` (300 sites in `capstan_rt.h`; same basic block, transitive allocating calls) | test |
| Every generator store is barriered, fresh or classified | `tests/gc/barrier_sites.py` (`codegen.cap` lint, 103 `store(g, ...)` sites in `native.cap`, every `->` store in the generated C of the compiler and corpus) | test |
| Sticky-mark minor collection is safe given (I) | `verification/gc_generational_model.cap`: random mutator runs over an abstract heap check (I) and minor safety at every minor collection; negative controls drop barriers and must be caught | model, not proof |
| Programs that fit with full collections fit with generations | full collections above an eighth of the heap limit; `tests/run.sh` runs the compiler at its full-only peak heap on both backends | test |
| Native collector's raw memory is checked | `tests/native/checked_collector.py`, extended: the mark-clearing pass is a checked function with an injected fault of its own | test |

Owed, and not claimed: no theorem about the generational collector. The abstract GC model
(`verification/gc_model.cap`) still describes a full collection only; a proof that a minor
collection marks every object the full mark reaches when (I) holds would extend it with the
transition `gc_generational_model.cap` exercises. GC17 (single-thread isolation) must cover
the store log and the remembered set: no barrier runs during a collection, which holds today
because the collector allocates nothing and runs no program code, but is not checked by a
test of its own. Per-actor heaps (section 6) need the barrier to find the object's heap.



## 8. Measurements

Instructions executed (cachegrind `I refs`, which machine load does not change) and peak
resident memory, x86-64 Linux, 10 December 2026. *base* is `origin/main` at 7d822f19 (full
collections only, no barriers); *gen0* is this branch with `CAPSTAN_GC_GEN=0` (barriers
present, every collection full); *gen1* is this branch as shipped. The self-compilation is
the compiler compiling the compiler's sources to C (`build`, with no option: the compiler reaches Seachest by its pinned text), run by the
compiler each backend built. Wall times were taken on a machine shared with other jobs and
are not reported.

| Workload | base Ir | gen0 Ir | gen1 Ir | gen1 vs base | base RSS | gen1 RSS |
|---|---|---|---|---|---|---|
| C: self-compilation | 7.725 G | 8.009 G | 6.785 G | −12.2% | 76.7 MB | 83.7 MB (+9.2%) |
| native: self-compilation | 35.27 G | 35.69 G | 28.24 G | −19.9% | 81.2 MB | 89.4 MB (+10.1%) |
| C: bench/alloc | 1.060 G | 1.049 G | 1.047 G | −1.2% | 13.6 MB | 13.6 MB |
| C: bench/arrays | 232.3 M | 232.3 M | 221.9 M | −4.5% | 15.5 MB | 15.5 MB |
| C: bench/calls | 923.2 M | 923.2 M | 923.2 M | 0.0% | 13.6 MB | 13.7 MB |
| C: bench/fib | 5.01 M | 5.03 M | 5.03 M | +0.4% | 13.6 MB | 13.7 MB |
| C: bench/strings | 3.289 G | 3.288 G | 3.283 G | −0.2% | 14.7 MB | 15.2 MB |
| native: bench/alloc | 8.174 G | 8.223 G | 8.476 G | +3.7% | 13.6 MB | 13.6 MB |
| native: bench/arrays | 1.029 G | 1.055 G | 1.038 G | +0.9% | 131.3 MB | 131.3 MB |
| native: bench/calls | 2.351 G | 2.352 G | 2.352 G | 0.0% | 13.6 MB | 13.6 MB |
| native: bench/fib | 1.018 G | 1.019 G | 1.019 G | +0.1% | 13.6 MB | 13.7 MB |
| native: bench/strings | 18.39 G | 18.41 G | 18.38 G | −0.1% | 13.6 MB | 13.6 MB |

The barriers cost 3.7% (C) and 1.2% (native) of the self-compilation when every collection
is full; generations save more than that. Peak memory stays within the bound of section 3
(+9–10% against about +12.5%). `bench/alloc` keeps almost nothing alive (2.4 KB), so a full
collection costs as little as a minor one and the native barrier's calls are pure overhead;
before native literals evaluated their fields first (section 2) it cost +52%.

**The budget rule (11 December 2026).** The table above was measured before the rules of
section 3 that keep the heap within the full-only budget B. With a young generation fixed at L
after every minor collection, the 4 MiB PNG workload of `tests/shroud/check_png_budget.py`
peaked at 94.2 MiB (94.3 MiB under the sanitizers), over the test's 96 MiB ceiling on CI. The
figures below are `CAPSTAN_GC_STATS` peak heap and cachegrind `I refs`, x86-64 Linux; *before*
is this branch at 6227b2ca, *after* is it with the budget rule, *gen0* is either with
`CAPSTAN_GC_GEN=0`. The self-compilations are the compiler compiling its own sources, to C by the
C-built compiler and natively by the natively built one.

| Workload | before peak | after peak | gen0 peak | before Ir | after Ir | gen0 Ir |
|---|---|---|---|---|---|---|
| C: PNG workload, -O2 | 94.2 MiB | 77.0 MiB | 77.0 MiB | | | |
| C: PNG workload, ASan+UBSan -O1 | 94.3 MiB | 77.1 MiB | 77.1 MiB | | | |
| native: PNG workload | 82.8 MiB | 88.1 MiB | 88.3 MiB | | | |
| C: self-compilation | 66.5 MiB | 61.5 MiB | 55.9 MiB | 6.292 G | 6.488 G | 7.474 G |
| native: self-compilation | 202.9 MiB | 165.1 MiB | 183.0 MiB | 19.06 G | 19.73 G | 21.36 G |
| C: bench/alloc | 8.3 MiB | 9.2 MiB | | 1.047 G | 1.041 G | |

Generations now save 13.2% (C) and 7.6% (native) of the self-compilation's instructions
against every collection full, where they saved 15.8% and 10.8% with the fixed young
generation. On the PNG workload the C collector now peaks exactly where the full-only one does.
`origin/main` at eb2fd86b peaks at 69.0 MiB there under the sanitizers (77.1 MiB at -O2), but
only because, when the gallery export collects, no stale stack word there still points at the
rejected 2048×512 image, dead after its `png_write`; with this branch's runtime one does, with
every collection full too, so its 8 MiB pixel list is kept (the conservative stack scan of
section 4). When the program reads that image once more at its end, main also peaks at
77.0 MiB. The native figure rose because its peak is the highest address the bump pointer
reaches: with the budget rule, the last collection before the 32 MiB list buffer is
allocated leaves no hole large enough for it, as with every collection full; the old
policy's last full collection happened to leave one. Only the C build of this workload has a
peak-heap budget (`check_png_budget.py`, now 88 MiB); the native figure is measured here,
not tested.
`bench/alloc` keeps less than M alive, so its young generation is M after every collection, as
before. In C its old generation never grows by M/4 between full collections, so with the
old-growth rule measured against max(L, M) it now runs a full collection only after every
eight minor ones, where before it ran one every other collection.

**Review rv38 (11 December 2026).** The native old-growth rule now also measures against
max(L, M), as C's does: `bench/alloc` natively then runs 34 minor and 5 full collections
instead of 19 and 20, 8.289 G instructions instead of 8.476 G, peak 4.0 MiB either way; the
native PNG workload is unchanged (88.1 MiB). After main was merged (the compiler's sources
grew), the self-compilations measure: native 184.3 MiB peak and 22.23 G instructions, against
218.2 MiB and 23.55 G with every collection full (the same 184.3 MiB and 22.23 G with the
native old-growth rule measured against L); C 64.4 MiB peak against 66.5 MiB full-only. The
rules are now tested by their effects: `test_gc_generational_policy` (C, rules 1 and 2
through `cap_gc_collect_kind` and `cap_gc_alloc`), `tests/gc/gen_policy_native.py` (native,
exact minor and full counts, each with the rule removed as a negative control) and the PNG
budget at 88 MiB, which the fixed young generation (94 MiB) exceeds.

**Heap growth and the eighth of the limit (13 December 2026, #1101).** C self-compilation,
`peak_heap` and cachegrind `I refs`; *before* is the policy above, *after* adds the heap-growth
rule and moves the limit rule from a quarter to an eighth.

| Tree | before | after | full-only |
|---|---|---|---|
| #1074 (sink integration) at f6bf8eec | 89.0 MB, 8.121 G | 82.4 MB, 8.267 G | 78.7 MB, 9.372 G |
| main at f7aa1473 | 70.4 MB, 7.070 G | 72.0 MB, 7.102 G | 71.6 MB |

At their own full-only peaks as `CAPSTAN_MAX_HEAP`, the C compiler collects exactly as the
full-only collector does (#1074: 35 full collections; main: 34; same peak, identical output),
and the native compiler fits main's full-only peak of 90.4 MB (4 minor, 81 full collections,
identical output). `tests/gc/gen_policy_native.py` runs its first program under a 64 MiB
limit: 2 minor and 12 full collections with the rule at an eighth, 6 and 10 at a quarter.

