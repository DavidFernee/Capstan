- Standard library: `lib/std/core.cap` and `lib/std/collections.cap`, loaded with
  `import std "core";` and `import std "collections";` (which imports `core`). `std/core` defines
  the one `Result<T, E>` that the library and programs share, so `?` crosses module boundaries. It
  also defines `Ordered<T>`, with impls for `int` (numeric order) and for `string` and `Tainted`
  (byte-lexicographic), plus `core_less` and `core_same`. `std/collections` adds a stable merge
  sort (at most n·⌈log2 n⌉ comparisons), `coll_is_sorted`, `coll_lower_bound`,
  `coll_find_sorted` (an `int?`, `none` when absent) and `coll_dedup_sorted` (a `List<T>?`,
  `none` for unsorted input rather than a list that keeps its duplicates; for membership checks
  on untrusted data, use `Set`). It also adds
  `Set<T>` (an AVL tree) and `Queue<T>` (two stacks), each with a capacity fixed at creation
  (`coll_set_new<T>(n)`, `coll_queue_new<T>(n)`). Every operation has a guaranteed bound:
  O(n log n) sorting, O(log n) set operations, O(1) push and amortised O(1) pop (a single pop may
  move up to the capacity). Operations that can fail return enums, never a bool or int code:
  `Set.add` returns `SetAdd` (`Added`, `Present`, `Full`), `Set.remove` returns `SetRemove`
  (`Removed`, `Absent`) and `Queue.push` returns `QueuePush` (`Pushed`, `Full`). A set's count
  changes exactly when a node is physically added or detached (removal takes a two-child node's
  successor by shape, with no comparisons), so even under an order that is not a strict weak
  order, or a key changed after insertion, the count equals the number of nodes and stays within
  the capacity; only membership and order answers can then be wrong. `Set.valid()` checks
  heights, balance, the whole in-order sequence and the count. Tested by
  `tests/std/collections_tests.cap` (including such orders, mutated keys and the sort's comparison
  bound) and a differential test against a Python model on both backends
  (`tests/std/collections_diff.py`, covering sets, queues, sorting, stability, searching and
  deduplication of sorted and unsorted input; it fails if any kind of operation is never run). `lib/std/` and `tests/std/` are now in the formatter check.
