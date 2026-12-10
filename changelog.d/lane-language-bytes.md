- **`Bytes` and `ByteBuffer`**, the packed byte types of sink types decision S2 (section 3.1 of
  `docs/proposals/SINK-TYPES-S2-FILE-CONTENTS.md`, stage 3 of its order of work). `Bytes` is an immutable sequence of
  bytes that is not text: `bytes("...")` from fixed text, `bytes_of_text(t)` from any text, `bytes_of_list(l)` →
  `Bytes?` (none if a value is outside 0..255), with `len()`, `at(i)`, `slice(a, b)`, `==` and `!=`. `ByteBuffer` is
  the growable one: `byte_buffer(capacity)`, `push`, `set`, `at`, `len`, `append(bytes)` and `freeze()`, which gives
  the `Bytes` and leaves the buffer empty. Nothing converts either to text (no print, `+`, interpolation, comparison
  with text, escaper or validator: CWE-704), and **no write or other sink accepts them**: under S2 bytes reach a file
  only inside a declared format, which is the next stage. Stored one byte per element and never scanned by the
  collector, in the C runtime, the native runtime and stage 0; `tests/unit/bytes_agree.py` holds the three to one
  model, stop by stop.
- **Behaviour change:** `bytes`, `bytes_of_text`, `bytes_of_list` and `byte_buffer` are builtin names and `Bytes`
  and `ByteBuffer` are type names, so a function, struct, constant, policy or enum may no longer take them
  (CWE-694). Four test helpers named `bytes` are renamed (`tests/std/utf8_tests.cap`, `tests/fs/fs_list.cap`,
  `tests/seachest/kem-aead/kem_aead.cap`, `tests/seachest/approval/approval.cap`); a parameter, local or field
  named `bytes` is unaffected.
- Not in this change: `FileFormat` and declared formats, a write that takes one, and the native backend's image
  moving off `string` (stages 4 and 6 of the S2 order of work). `compiler/main.cap` still writes the image with
  `write_file()`.
