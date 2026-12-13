- `lib/std` decoders migrated to labelled numbers (IMPLICIT-FLOW-V0.1 step 3b-1, decision 19):
  positions, counts, code points, byte tests, parsed numbers and regex spans and budgets that
  `lib/std/text`, `utf8`, `num`, `encoding` and `regex` compute from input are `Tainted int` or
  `Tainted bool`; regex patterns, which are program text, are decoded unlabelled. The
  differential drivers in `tests/std` and `tests/fs/fs_list.cap` read input through
  `lib/std/text` and `lib/std/encoding` instead of decoding bytes themselves, and print bytes in
  hexadecimal. Stage 0 accepts `private` functions. `lib/std/` and `tests/std/` leave the
  transitional list.
