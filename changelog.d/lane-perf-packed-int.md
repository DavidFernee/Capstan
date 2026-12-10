- Packed `List<int>` in the C backend: its storage is allocated pointer-free, so the collector no
  longer scans integer lists (and an integer that looks like an address no longer keeps memory
  alive), as the native backend already did. Elements, checks and every list operation are
  unchanged; generic code is monomorphised first, so an instance at `int` is packed too. A
  2,000,000-element list live across eight collections takes 5.7% fewer instructions.
