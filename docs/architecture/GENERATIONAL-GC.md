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
  have grown by a quarter since the last full collection, when more than half of the heap
  limit is in use, and whenever the heap limit is near
  (the paths that collect because an allocation would exceed `CAPSTAN_MAX_HEAP` always
  collect fully, so floating garbage never causes an out-of-memory stop that a full
  collection would have avoided).
- Otherwise it is minor. After a full collection the next comes, as before, after as much new
  allocation as is live (at least 8 MiB in C, 4 MiB native); after a minor one, after as much
  as was live at the last full collection, not as much as is marked now (which counts old
  garbage).
- **Peak bound.** With L the live size at the last full collection, a full-only collector's
  heap peaks near 2L (L live plus L of new allocation). Here the old generation is at most
  1.25 L before a full collection is forced, and new allocation between collections at most
  L, so the heap peaks near 2.25 L: at most about 1.125 times the full-only peak, apart from
  fragmentation, which no non-moving collector bounds. Above half of the heap limit every
  collection is full, so near the limit the collector behaves as the full-only one, and
  `tests/run.sh` checks on both backends that the compiler, which fits within the peak heap
  of its full-only self-compilation, still fits there with generations on. Measured figures
  are in section 8.
- No program is stopped for exhaustion after only a minor collection: every path that would
  report the heap limit exceeded or out of memory runs a full collection first and decides
  on what is left after it (rv24 L3; in the native allocator the `collected` flag must not
  let a minor stand in for that full collection).
- Only a full collection clears marks. Every path that cleared a mark as part of sweeping
  (the C all-marked page shortcut, the per-slot clear, secret pages, large objects; the
  native sweep's `hdr - 1` and `rt_sweep_quarantine`) keeps it now (rv24 L6).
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
to be pointer-free.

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

First, invariant (I) itself, before the minor marks: every old scanned object is walked, and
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
existing single instance is `cap_gc`, and the generational functions take the heap as a
parameter. In the native runtime the heap record is the collector's fixed data words, which
already hold all of its state.

For v0.7 (note only, rv24 L4): with several heaps a barrier must record into the heap that
owns the *object*, not the running actor's, if objects can ever be shared; the C side would
find the heap from the page, and the native heap record needs an indirection from the fixed
words to a per-heap record.

## 7. Evidence and what is owed

| Claim | Evidence | Status |
|---|---|---|
| No minor frees an object a full mark reaches, on the runs tested | `CAPSTAN_GC_GEN_VERIFY` over the suite, fuzzers, bootstrap | test |
| Every runtime store site is barriered or classified | `tests/gc/barrier_sites.py` | test |
| Every generated store is barriered or fresh | `tests/gc/barrier_sites.py` on compiled corpus | test |
| Sticky-mark minor collection is sound given (I) | executable model `verification/gc_model.cap` (generational transition) | model, not proof |
| Allocator and GC abstract model, GC17 (single-thread isolation), `tests/native/checked_collector.py` | must be extended for minor collections and the remembered bit | owed |

No theorem about the generational collector is claimed. The abstract model's transactional
collection must gain a minor transition (sticky marks, remembered set) with the property that
a minor marks every object the full mark reaches when (I) holds; GC17 must cover the store
log (no barrier runs during a collection); and the checked-collector test must inject a
missing barrier and show that the verification mode stops the program.
