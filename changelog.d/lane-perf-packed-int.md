- Packed `List<int>` in the C backend: its storage is allocated pointer-free, so the collector no
  longer scans integer lists (and an integer that looks like an address no longer keeps memory
  alive), as the native backend already did. Elements, checks and every list operation are
  unchanged; generic code is monomorphised first, so an instance at `int` is packed too. A
  2,000,000-element list live across eight collections takes 5.7% fewer instructions.
- Unboxed `int?` and `bool?`. In generated C they are a value and a presence flag (`CapOptI`)
  everywhere: variables, fields, parameters, results, enum payloads and policy arguments, and
  `Map<int>.get` and `List<int>.pop` no longer allocate a box. In the native backend they are two
  words in local variables and struct fields; parameters, results and payloads keep the one-word
  boxed form, converted where a value crosses. `none`, `if (let ...)`, grant argument comparison
  and every other behaviour are unchanged; stage 0 keeps its own representation. A loop that
  assigns an `int?` local and two `int?` fields each iteration now allocates nothing (19 MB before
  in C, 58 MB natively) and takes 4.0 times fewer instructions in C and 10.8 times fewer natively.
