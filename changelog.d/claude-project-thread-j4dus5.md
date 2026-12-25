- **Untrusted text cannot lose its mark by being copied byte by byte (#1209).** The implicit-flow stack
  (#1109 to #1128) is completed and joined with number types read from bytes. A number, truth value or
  byte that comes from input has a labelled type (`Tainted int`, `Tainted bool`, `ByteInt`) in every
  file, and only a validator gives a plain one. Where control repeats, a literal that the sink's encoder
  would have changed is not written, returned, stored or joined into a text type under a choice that
  input made (CWE-20). A function that two places call counts as repeated, and what a file or directory
  operation answers counts as input. Fixed text in a variable that input may have replaced counts as
  picked by input, and so does all that a loop ended by input does inside another. What a clock answers
  counts as input. This replaces the laundering analysis. The lists of files that were exempt are
  deleted.
- **`trust()` is removed.** No declaration makes input trusted; using the name is an error that says what
  to do instead. `hash()` still refuses input, which is hashed with `seachest_digest()`.
- **Raw output takes no rebuilt text.** `stdout_write` takes fixed text, a text type, `FileBytes`, or JSON
  assembled with `escape_json()`; `tcp_send`, `udp_send` and `display_send` take `Bytes`.
- Seachest's byte lists are all `List<Tainted int>`, inside and out. Its result enums are opaque.
- **Seachest sessions.** Secrets kept in the module belong to a session (`seachest_session_open`,
  `_close`, `_live`, `_has_room`, `_reserve`), one for each conversation, with at most 8,192 live secrets each and 65,536 for a
  module handle, 32 of them set aside for each of the 1,024 sessions it can have open. One that is full is refused by name.
  What HKDF and HMAC derive from a secret is never reported approved.
- Aldis keeps every root, chain, header and message key as a Seachest handle, in a session for each
  conversation. A replaced session or prekey store is refused by name, and `aldis_session_close` and
  `aldis_p4_reject` wipe what is no longer needed. When others have used every secret, a conversation
  gives up its keys for late messages rather than stop, new ones still open, and a message that is
  refused changes nothing. The derived bytes change, because Seachest binds each output's usage,
  length and place.
- Shackle, Shroud, Halyard, `lib/net`, the tools and the demos take labelled input. `lib/std/text.cap` gains
  `text_byte()` and `text_part()`, and `lib/std/csv.cap` writes CSV reports.
- CCAM's validator has the same rules: `int tainted` and `bool tainted`, and a whole-program check that
  input does not choose text piece by piece (`label_choice`, `label_origin`).
- A program that loads any file of Seachest, not only its API, runs the hash and password builtins from that
  same copy.
