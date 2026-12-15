- The native compiler compiles itself within a much smaller heap: the smallest limit under
  which it compiles itself (N5) is about 47 MiB, where it needed all of its 64 MiB budget, and
  its peak under the 64 MiB limit is about 51 MiB. Near the heap limit (more than an eighth of
  it bumped), the native collector's sweep merges a run of two or more dead blocks into one
  block when the run is longer than 256 bytes or its blocks average more than 48 bytes, and
  the allocator splits merged blocks before it grows the heap; runs of a few short strings keep
  their sizes for exact reuse, so no measured program needs a larger heap than before
  (tests/gc/heap_minimum.py). The C generator keeps no text from its range-analysis passes,
  and after checking the compiler shares equal types among the syntax tree's nodes
  (tests/unit/types_after_check.py checks that nothing after checking changes a type).
  Generated C is unchanged; native executables differ only in the runtime's collector and the
  allocator routine.
