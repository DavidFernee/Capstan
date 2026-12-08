- Standard library: `lib/std/num.cap`, checked number conversion in Capstan (T4).
  `num_parse_dec` accepts exactly the canonical decimal grammar of `validate_int()`;
  `num_parse_dec_in` matches `validate_range()`; `num_parse_hex` takes 1..16 digits of either case
  as 64 bits. `num_to_dec` gives `int_to_str()`'s bytes, and `num_to_hex` gives zero-padded
  lowercase two's complement. Overflow gives `none`; it never wraps or stops. Tested by
  `tests/std/num_tests.cap`, and by a differential test against the C builtins and Python on both
  backends (`tests/std/num_diff.py`).
