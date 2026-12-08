- Standard library: `lib/std/json.cap`, a strict, bounded JSON parser and writer.
  `jv_parse(t, limits)` returns `Result<JsonValue, JsonError>` (an error carries a byte offset and
  a fixed reason). It accepts exactly RFC 8259 plus I-JSON (RFC 7493): well-formed UTF-8, checked
  with `std/utf8`; no lone surrogates; and no duplicate member names (CWE-436). The limits are
  total bytes, nesting depth, value count and decoded string length; each is checked before the
  work it guards. Also `jv_get`, `jv_as_int` (canonical integers only) and `jv_write` (compact, in
  `escape_json`'s escaping). Decoded strings, number texts and written output stay `Tainted`.
  Tested by `tests/std/json_tests.cap` and a differential test against a strict profile of
  Python's `json` on both backends (`tests/std/json_diff.py`).
