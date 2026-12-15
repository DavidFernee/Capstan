- The native compiler compiles itself within a much smaller heap. The smallest limit under
  which it compiles itself (N5) is about 47 MiB, where it needed all of its 64 MiB budget, and
  its peak under the 64 MiB limit is about 54 MiB. Near the heap limit (more than an eighth of
  it bumped), the native collector's sweep merges a run of two or more dead blocks into one
  block when its blocks average more than 48 bytes, or when it is longer than 256 bytes and
  its block sizes differ by more than 16; runs of short strings of about one size keep their
  sizes for exact reuse. While merged small blocks exist (a fixed word of its own,
  RT_D_MERGED), the allocator splits them before it grows the heap, and every block is at
  least 24 bytes. On the programs measured for #1163, none needs a larger heap than before
  (tests/gc/heap_minimum.py checks four of them, and that each mechanism is needed); other
  allocation patterns may need slightly more or less. The C generator keeps no text from its
  range-analysis passes, and after checking the compiler shares equal types among the syntax
  tree's nodes (tests/unit/types_after_check.py checks from the source that nothing after
  checking writes a type, and the test toolchain compares a fingerprint of every node's type
  before and after code generation). Generated C is unchanged; native executables differ in
  the runtime's collector and the allocator routine they embed.
