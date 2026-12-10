- Standard library: `lib/std/core.cap` and `lib/std/collections.cap`, loaded with
  `import std "core";` and `import std "collections";` (which imports `core`). `std/core` defines
  the one `Result<T, E>` that the library and programs share, so `?` crosses module boundaries. It
  also defines `Ordered<T>`, with byte-lexicographic impls for `int`, `string` and `Tainted`, plus
  `core_less` and `core_same`. `std/collections` adds a stable merge sort, `coll_is_sorted`,
  `coll_lower_bound`, `coll_find_sorted` and `coll_dedup_sorted`. It also adds `Set<T>` (an AVL tree)
  and `Queue<T>`, each with a capacity fixed at creation (`coll_set_new<T>(n)`,
  `coll_queue_new<T>(n)`). Every operation has a guaranteed bound: O(n log n) sorting, O(log n)
  set operations and amortised O(1) queue operations. `Set.add` returns the enum `SetAdd`
  (`Added`, `Present`, `Full`) rather than an int code, and counts only an insertion that
  happened, so an order that is not a strict weak order cannot make the count disagree with the
  tree. Tested by `tests/std/collections_tests.cap` and a differential test against a Python
  model on both backends (`tests/std/collections_diff.py`). `lib/std/` and `tests/std/` are now in
  the formatter check.
