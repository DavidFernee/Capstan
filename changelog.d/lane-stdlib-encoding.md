- Standard library: `lib/std/encoding.cap`, strict hexadecimal and RFC 4648 base64: `enc_hex`,
  `enc_hex_decode`, `enc_base64`, `enc_base64_decode` (§4, padded), `enc_base64url` and
  `enc_base64url_decode` (§5, unpadded). Decoders accept only the canonical encoding (§3.5):
  no whitespace, no foreign alphabet, padding exactly where required, and zero unused bits.
  So no two strings decode to the same bytes (CWE-180). Each decoder takes a maximum output size.
  Results stay `Tainted`. Tested with the §10 vectors and a differential test against Python's
  `base64` on both backends (`tests/std/encoding_diff.py`).
