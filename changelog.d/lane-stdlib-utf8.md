- Standard library: `lib/std/utf8.cap`, the first module of `lib/std/` (STDLIB-V06 P1). Strict
  UTF-8 for untrusted text: `utf8_error_offset`, `utf8_is_valid`, `utf8_count`,
  `utf8_decode_scalars` (with a required scalar limit), `utf8_encode_scalar`, `utf8_encode`,
  `utf8_scrub` (explicit U+FFFD replacement of maximal subparts), `utf8_floor_boundary` and
  `utf8_truncate`. Overlong forms, surrogates, values above U+10FFFF, stray continuations and
  truncated sequences are rejected. No function turns `Tainted` into `string`: encoding returns
  `Tainted`. Tested by `tests/std/utf8_tests.cap` and by a differential test against Python's
  strict and replacing codecs on both backends (`tests/std/utf8_diff.py`, 20,000 records per run).
