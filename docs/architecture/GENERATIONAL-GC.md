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

**Fresh objects need no barrier.** A store into an object allocated with no allocation in
between is a store into a young object, which a minor collection traces in full if it is
reachable. The code generators use this for construction only, and arrange it explicitly: a
struct or enum literal evaluates all its field expressions first, then allocates, then stores
them (section 4). Any store into an object after a possible allocation gets a barrier.

**Pointer-free and secret objects need no barrier**: the collector never scans them, so what
they hold is never a reference.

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
  have grown by half since the last full collection, and whenever the heap limit is near
  (the paths that collect because an allocation would exceed `CAPSTAN_MAX_HEAP` always
  collect fully, so floating garbage never causes an out-of-memory stop that a full
  collection would have avoided).
- Otherwise it is minor. The allocation threshold that triggers a collection is unchanged.
- `CAPSTAN_GC_STRESS=N` keeps the same policy, so stress runs exercise minor collections.
- `CAPSTAN_GC_STATS=1` reports minor and full counts separately.

## 4. Where barriers are emitted

### C backend (conservative collector, `runtime/capstan_gc.h`)

The C collector scans objects conservatively, so any word of a scanned object may act as a
reference. To keep the verification mode exact (section 5), the C backend records **every**
store into a scanned heap object, whatever the stored value's type; a store of an integer
costs the barrier's one comparison when it repeats the last object.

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
- **Enumeration test** (`tests/gc/barrier_sites.py`): (a) lists every store into memory
  reached through a pointer in the runtime headers (assignments through `->`, `[]` or `*`,
  and `memcpy`/`memmove`/`memset` destinations) and requires each to appear, by function,
  in the classified inventory `tests/gc/barrier_sites.txt`; a site classified `wb` must be
  followed in its function by a `cap_gc_wb` call with no allocating call in between. (b)
  compiles the compiler and the test corpus to C and requires every store through `->` in
  generated code to be either followed by `cap_gc_wb` on the same object or part of a
  fresh-object initialisation whose values are plain temporaries. A new store site of
  either kind without a barrier or a classification fails the test.

### Native backend (precise collector, `lib/native/rt.cap`, `compiler/native.cap`)

The native collector knows exactly which words are references, so only stores of
references need barriers. The card is the block header: bit 1 of the header word (bit 0 is
the mark) means *remembered*. The barrier, after storing a reference into block `b`, does:
if `b` is marked and not remembered, set the bit and push `b` on the remembered set. The
remembered set lives in the mark stack, which is otherwise empty between collections; its
bound is unchanged because remembered blocks are old and marking only pushes unmarked blocks,
so every block is on the stack at most once. A minor collection starts from that stack.

## 5. Verification mode

`CAPSTAN_GC_GEN_VERIFY=1` (both backends) checks every minor collection against a full one:

1. run the minor mark;
2. save its marks, clear every mark, and run a full mark from the same roots;
3. if any allocated object is marked by the full mark and not by the minor mark, stop with
   `generational collector would free a reachable object [CWE-416 prevented]` (status 101);
4. otherwise restore the minor marks and sweep as the minor would.

The full mark reaches a superset of what any correct minor must keep, so a missed barrier
anywhere that a run exercises shows up as a failure at the next minor collection. The test
suite, the fuzzers and the bootstrap run in this mode with `CAPSTAN_GC_STRESS` so that minor
collections happen often. The mode cannot find a barrier missing from code no test runs;
that is what the enumeration tests of section 4 are for.

## 6. Per-heap state

All generational state (generation counters, the store log and its filter, the cards, the
minor/full policy and the verification switch) belongs to the heap record, not to separate
globals, so that per-actor heaps (CONCURRENCY-IMPLEMENTATION-PLAN D2/D10/D15/D29) reuse it
unchanged: an actor's heap is a separate record with its own cards and log, and a barrier
records into the heap of the running actor. In the C runtime the record is `CapHeap`; the
existing single instance is `cap_gc`, and the generational functions take the heap as a
parameter. In the native runtime the heap record is the collector's fixed data words, which
already hold all of its state.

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
