- **CCAM's JSON decoder exists** (`verification/ccam_decode.cap`, interface I02). It reads a program
  that nobody has checked under I02's ceilings and gives either the typed program or one refusal: a
  category and the offset of the first offending byte, in the contract's order. Tested against a
  second decoder on every vector group that I02 asks for and on generated documents; not proved.
- **`bin/capstan-record` runs an image that reports a result record** (interface I03): a wall-clock
  deadline, a private in-memory file of at most 1,136 bytes on descriptor 3, no other descriptor,
  argument or environment, and a closed list of reasons when there is no result. It prints the
  digest of the exact bytes that ran. `bin/capstan-launch` now passes directories from descriptor 4 up.
- **The native image checker's work is bounded** (`tools/native_check.cap`): 100,000,000 table words
  over one check, where the compiler's own image needs 146,668. It also asks for the emitter's
  whole fixed data area. The emitter refuses to write an image over the checker's ceilings.
- **A direct native image is bound by digest to what it was made from**
  (`docs/architecture/CCAM-BINDING.md`): its sources, import manifest, options, checker, target
  contract, CCAM program and budget. `tools/ccam_binding.py` computes every digest again before the
  image is published and publishes nothing if one differs. `capstan-test native --direct --binding
  FILE` keeps the record, and `capstan-record --binding` runs only the image it names.
