- Seachest: AES-256 key wrapping for keys at rest (NIST SP 800-38F KW, the forward cipher
  wrapping), the first storage service for Aldis. A key-wrapping key (`SeachestWrapKey`, from
  `seachest_wrap_key_generate` or `_import`) wraps the module's AES-256-GCM keys
  (`seachest_aead_key_wrap`, `seachest_aead_key_unwrap`) and other key-wrapping keys
  (`seachest_wrap_key_wrap`, `seachest_wrap_key_unwrap`) into 48-byte blobs, whose
  authenticated 8-byte header names the key's type, so a blob cannot come back as another
  type of key or lose an open-only restriction; `seachest_wrap_key_zeroise` destroys it.
  Unwrapping runs every step whatever the data, folds the integrity check into one
  accumulator, fails closed and returns no part of the payload. `lib/seachest/aes.cap` gains
  the bitsliced inverse cipher (FIPS 197 §5.3), and the new `lib/seachest/kw.cap` implements
  KW and KWP (KWP is self-tested but offered by no service). A new self-test,
  `SEACHEST_CAST_KW` (bit 4096), runs KW and KWP known answers in both directions; the
  test-only failure flags move up one bit each. `tests/seachest/kw/check.py` runs the inverse
  S-box on all 256 inputs, the inverse cipher on every 256-bit ACVP-AES-ECB case, 400 NIST
  CAVP KW/KWP vectors for AES-256 (failing unwraps included), RFC 3394 §4.6, cross-checks
  against pyca/cryptography at every KW length and many KWP lengths, crafted KWP texts with a
  wrong ICV, length indicator or padding, and bit-flip, truncation and length refusals. The
  CAVP registration adds ACVP-AES-KW (AES-256, payload 128-4,096 bits); the ACVP harness
  answers ACVP-AES-KW and ACVP-AES-KWP (all 1,200 AES-256 forward-cipher tests of each NIST
  sample, native and C builds), and trimmed samples join `tests/seachest/acvp/vectors/nist/`.
  The policy manifest gains the AES-256-KW algorithm, SP 800-38F and the `wrap-key` and
  `aead-wrap` services, and its check the matching fixed tables and registration rules. The
  timing test adds the inverse cipher and failing KW and KWP unwraps.
