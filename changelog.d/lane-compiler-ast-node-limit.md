- The compiler's aggregate syntax-tree budget, `MAX_TOTAL_AST_NODES`, rises from 150,000 to
  250,000 nodes across the compiler, the stage-0 bootstrap, the native seed's AST traversal
  primitive, the G1 I01 contract and Annex C of the specification, so the aggregate native driver
  (146,079 nodes on 9 December 2026) has headroom. The exact and one-over import-graph tests now
  use 2,500 and 2,501 constants with 50-literal sums, because single-literal constants would
  exhaust the 500,000-token budget first.
