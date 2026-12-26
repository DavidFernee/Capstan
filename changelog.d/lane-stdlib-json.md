- Standard library: `lib/std/json.cap` (`import std "json";`), a strict, bounded JSON parser and
  writer. `jv_parse(t, limits)` returns `Result<JsonValue, JsonError>` (an error carries a byte
  offset and a fixed reason). It accepts exactly RFC 8259 plus I-JSON (RFC 7493): well-formed
  UTF-8, checked with `std/utf8`; no lone surrogates; and no duplicate member names (CWE-436). The
  limits are total bytes, nesting depth, value count and decoded string length; each is checked
  before the work it guards. Also `jv_get` and `jv_as_int` (canonical integers only).
  `jv_write(v, limits)` returns `Result<Tainted, JsonError>`: it holds a value a program built to
  the parser's rules, refusing a `Number` whose text is not a JSON number (which would otherwise be
  written as structure, CWE-74), ill-formed UTF-8 (rather than replacing it, which could write two
  names as one) and duplicate names, and it bounds depth, values, string and output bytes, so a
  deeply nested or self-containing value is an error rather than unbounded recursion. What it
  writes, `jv_parse` reads back under the same limits. Decoded strings, number texts and written
  output stay `Tainted`. Tested by `tests/std/json_tests.cap` and a differential test against a
  strict profile of Python's `json` on both backends (`tests/std/json_diff.py`).
