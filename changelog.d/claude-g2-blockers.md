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
  It now fixes every header field, wants the data at the first page after the code with zero bytes
  between, refuses bytes after the data, and refuses a symbol map with a malformed line or no function
  (`tests/native/check_image.py`: 1,045 changed images and maps; the earlier checker fails 327).
- **The start-up check's place in a direct image is fixed** (interface I06, rule PIE07): the check must
  be the last thing in the image, on a multiple of 16, and jump to the program's first byte, with only
  `int3` between; an image over 1,052,678 bytes is refused by the step that adds the check and by the
  one that verifies it (`tests/unit/ccam_startup_verify.py`, vectors N15 and N27).
- **The native backend refuses jump distances that overlap or lie outside the code** (interface I06,
  F03), as the direct backend's linker does; no program's image changes. New tests hold the linker's,
  the label and the image limits at their exact values, and `tests/native/rel32_boundaries.py` has
  objdump confirm that every direct call and jump in the compiler's own image goes to an instruction.
- **A direct native image is bound by digest to what it was made from**
  (`docs/architecture/CCAM-BINDING.md`): its sources, import manifest, options, checker, target
  contract, CCAM program and budget. `tools/ccam_binding.py` computes every digest again before the
  image is published and publishes nothing if one differs. `capstan-test native --direct --binding
  FILE` keeps the record, and `capstan-record --binding` runs only the image it names.
- **The scalar profile has its own source vectors** (`tests/unit/ccam_scalar_vectors.py`, interface
  I01): evaluation order, short circuit, arithmetic at the least int, nested loops and literal forms
  run as direct images; 1,000 levels of nesting are taken and 1,001 refused; at most 50 syntax errors
  are reported; and a program outside the profile leaves no image.
  Every image's whole result record is compared with the reference machine running the CCAM document of
  its binding record, for these programs and 60 random ones of several functions (interfaces I02 and I03).
