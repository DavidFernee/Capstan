- Standard library: `lib/std/text.cap`, byte-level text operations. `text_find` (Knuth-Morris-Pratt,
  so a search is linear even on adversarial input), `text_contains`, `text_starts_with`,
  `text_ends_with`, `text_count`, `text_split` with a required part limit, `text_trim_ascii`
  (WHATWG ASCII whitespace only), ASCII case mapping and `text_ascii_eq_ignore_case`. Tainted input
  gives Tainted output; `_text` forms take and return trusted `string`. No Unicode case mapping or
  normalisation happens. Tested by `tests/std/text_tests.cap` and a differential test against
  Python's `bytes` methods on both backends (`tests/std/text_diff.py`).
