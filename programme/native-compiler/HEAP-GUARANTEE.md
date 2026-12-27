# What a heap limit guarantees (matrix B6, decision G1-C10, contract I04 §4.5)

- **Status:** for review, 28 December 2026. David chose option 1 of section 6 that day (G1-C15), and
  I04 §4.5 now states it. G1's final review accepted the formula as a specification
  (`G1-DECISION-RECORD.md` §5b). That the runtime keeps it is not yet shown to a reviewer: the three
  open points are in `G2-ACCEPTANCE-MATRIX.md`, B6. Nothing here is frozen.
- **Author:** Claude (CCAM thread).
- **Evidence:** the argument below, by hand, from the code of `main` at `69d685c1`, and
  `tests/gc/heap_guarantee.py`. No machine-checked proof.

## 1. The answer

I04 first declared a heap guarantee `G`: an allocation after which the reachable size is at most `G`
must succeed. G2 asked for the `G` that a configured limit `H` (`CAPSTAN_MAX_HEAP`) guarantees.

**No useful `G` close to `H` exists for either runtime.** Neither collector moves objects, so small
live objects can sit between dead ones and leave no gap that is large enough. The test has a
program that stops in the native runtime with 105 KB reachable under a 4 MB limit, and one that
stops in the C runtime with 1.0 MB reachable under 64 MiB.

What does hold uses three numbers instead of one. Just before an allocation let `L` be the bytes
of the live blocks, `B` how many there are, and `s` the block asked for. The allocation succeeds if

| Runtime | `H` is at least |
|---|---|
| native | `L + B × max(4088, s − 8) + s` |
| C | `65536 × P + Lbig + max(s, 65536)` |

where `P` is the number of 64 KiB pages with a live small object (2,048 bytes or less, so `P` is at
most the number of small objects) and `Lbig` is the bytes of the larger ones.

A `G` alone follows from these by assuming the worst: that all of `G` is objects of the least size,
16 bytes in CCAM's measure (CCAM-V02-MANAGED §7). It is sound, and small:

| `H` | native `G` | C `G` |
|---|---|---|
| 4 MiB | 8 KB | about 1 KB |
| 512 MiB | 92 KB | 131 KB |
| 16 GiB | 524 KB | 4.2 MB |

The native formula is `H ≥ G + 24·(G/16) + (G/16) × max(4088, G + 16)`; the C one is
`H ≥ 65536·(G/16) + G + 65536`. These are what the argument gives, not what programs usually need: the
random programs in the test ran in 1.3 to 3.3 times their reachable size.

## 2. Why the native bound holds

`lib/native/rt.cap`, `rt_gc_alloc`, `rt_sweep`, `rt_take_fit`:

1. Before "heap exhausted" there is always a full collection. After it every block is live (marked)
   or dead, and the dead blocks between two live ones form a run.
2. The dead run at the end of the heap goes back to the unused area. Every other run is followed by
   a live block, so there are at most `B` runs.
3. A run of 4,096 bytes or more becomes one free block. A shorter one may stay in pieces.
4. The search for a free block then fails only if no free block holds `s` bytes. So each run is
   either at most 4,088 bytes, or one block of at most `s − 8` (sizes are multiples of 8).
5. The used part of the heap is therefore at most `L + B × max(4088, s − 8)`. If `s` more bytes fit
   under `H`, taking them from the unused area succeeds.

The generational policy does not enter: step 1's collection is always full. A block is 16 bytes of
header and its contents rounded up to 8, at least 24, and can keep up to 16 spare bytes from the
block it was cut from. `L` counts blocks as they are.

## 3. Why the C bound holds

`runtime/capstan_gc.h`, `cap_gc_alloc_body`: an object over 2,048 bytes is charged its own size (a
secret one is rounded up to a page). A smaller one lives in a 64 KiB page that serves one size and
one kind. After the full collection that precedes "heap exhausted", pages with nothing live in them
are released as far as the request needs, so what is charged is at most `65536 × P + Lbig`.

This collector reads the stack without types, so "live" here is what it marks. A number that looks
like an address can keep an object alive that the program cannot reach. The C statement is
therefore about marked objects, and only tested, not guaranteed, for reachable ones. The test
allows 16 blocks for this. The C runtime is outside I04-G in any case (compatibility backend).

## 4. From CCAM's objects to native blocks

CCAM counts 16 + 8 bytes per field or cell for records and arrays, 16 plus the length rounded up to
8 for byte strings, and 24 for a box. A native block for the same object is that size, at least 24,
plus at most 16 spare: at most 24 bytes more. The formulas in section 1 use that.

This correspondence is **not true of today's native backend**, which does not take CCAM as its
input: it has its own lists (with spare capacity), strings and maps. Today `L` and `B` have to be
counted in native blocks, as the test does. It becomes true when the backend lowers CCAM's objects
one to one (migration plan, step 3), and has to be checked again then.

## 5. What this does not cover

- Actors' heaps, which have quotas and other ways to stop. They are outside I04 v0.1.0.
- `CAPSTAN_GC_VERIFY`, which never reuses dead blocks.
- A machine that cannot provide `H`. If less address space could be reserved, use the reserved size
  for `H`; the program then stops with status 102, not with the limit's 101.

## 6. What was decided

I04's first rule cannot be met near the limit by either runtime as built. **David chose option 1**
(28 December 2026, G1-C15). The choices were:

1. **Restate the rule in three numbers** (`L`, `B` and `s`, as in section 1). True today, needs no
   runtime change, and still lets a reviewer check a given program. Harder to use: a program's
   author has to bound how many objects it keeps, not only their size.
2. **Keep the rule and accept the small `G`** of the table. True today and simple, but it promises
   92 KB of a 512 MiB limit.
3. **Keep the rule and change the native runtime** so that `G` can be near `H`: a collector that
   moves objects, or a limit that counts live bytes while the address range is much larger. The
   second needs no moving, but with today's placement 47 bits of addresses would give only about
   47 MB, so it also needs pages that each serve one size. Physical memory could then exceed `H`,
   and running out of it would be I04-PA's separate outcome.

Option 3 stays possible later, if a plain `G` is wanted.

## 7. The test

`python3 -I tests/gc/heap_guarantee.py build/capstanc` (about 25 seconds; part of `tests/run.sh`).
It runs lists of allocations at exactly the limit section 1 gives, in both runtimes, and requires
the right output: random lists, much garbage with little live, sizes that double, and one small
object kept after each gap. It requires the two programs of section 1 to stop with CWE-400. With
the last full collection taken out of either runtime, its bound must fail. `--search` prints the
smallest limit each list runs in.
