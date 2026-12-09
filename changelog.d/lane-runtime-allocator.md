- Runtimes: the allocator and the garbage collector do the same work in fewer steps; no program's
  behaviour changes. Native runtime (`lib/native/rt.cap`): the sweep links short dead runs onto the
  free lists itself, marking is one loop that reads the heap bounds once, and the slow allocation
  path cuts a group of small blocks from the large free list at a time. C runtime
  (`runtime/capstan_gc.h`): marking checks the page table's invariants once a collection and finds a
  slot by multiplication, allocation finds its size class in a table and its page without a lookup,
  and a page whose every slot is live is not swept slot by slot. The compiler compiling itself to C
  takes 42% fewer instructions when built natively (57.5e9 to 33.2e9) and 10% fewer when built
  through C (8.05e9 to 7.22e9), against `main` at 9f2a52c1; `bench/alloc.cap` and
  `tests/gc/churn.cap` take half as many natively, with cache misses and peak memory unchanged
  (`docs/NATIVE-BACKEND.md`, `docs/assurance/RUNTIME-ARCHITECTURE.md`). Every check, the heap
  limit, the zeroing of fresh and freed memory, `CAPSTAN_GC_VERIFY` and `CAPSTAN_GC_STRESS` are as
  before; the machine code `compiler/native.cap` emits is unchanged. After review: a page table
  the C runtime's marking would misread stops a collection (an entry without a base, a base that
  is not the start of a page, a page out of reach of a probe from its slot, a table and a page
  list that do not name the same pages; all checked once a collection, before marking), a group
  of small blocks is cut only for a size that can stand as a free block, the native sweep refuses
  a block smaller than `RT_MIN_BLOCK` where it first reads it, and
  `tests/native/checked_collector.py` plants thirteen more collector faults, one for each check
  the marking loop, the sweep and the group refill make, each of which must stop the program.
- Runtimes: `Map.remove` is no longer linear in the largest size the map has had (CWE-407). The
  index never shrank and each compaction cleared all of it, so in a map emptied of 200,000 keys
  every set-and-remove pair cost a pass over a 4 MiB index. Compaction now keeps a prefix of the
  index, halved while fewer than an eighth of its slots would be used (never below 16); nothing is
  allocated and insertion order is unchanged. `tests/native/map_remove_after_peak.cap` runs 400,000
  such pairs under a time limit on both backends (C runtime 73 s to 0.11 s; native runtime more than
  60 s to 0.61 s).
