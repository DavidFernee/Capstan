- **More of the language lowers to CCAM (migration plan steps 2.4 to 2.12, and 2.14 and 2.15 in
  part).** The lowering to CCAM v0.2-M (`verification/ccam_lowering_m.cap`) takes structs,
  `List<T>`, `Map<T>`, optionals, constants, enums with `match` and `?`, closures, bit operations,
  `wrapping_` arithmetic, `print`, `exit`, interpolation, `LogText`, `Html`, `CsvText`, the
  escapers and `validate_ident`, `validate_int` and `validate_range`, with the source's run-time
  checks, order of evaluation and module privacy. A map there is a balanced tree with no random
  key, so that no choice of keys makes it slow (CWE-407). The profile gains eleven instructions
  for the bit operations (amendment 1, G2-1) and the escapers and validators as intrinsics that
  compute their results (R1). Printing and exiting are effects there, and only a function that
  needs one is given the capability for it. Untrusted text, and the numbers and truth values
  computed from it, keep their labels all the way, and the validator works the labels out again.
  `args`, `read_line` and `read_bytes` are lowered. `RelPath` and `PathName` are types that only
  one pinned module of the document can make or read (CWE-22). A `Directory` is a capability whose
  rights are written in the operation that gives it, and files are read, written and removed only
  beneath one. `Bytes`, `ByteBuffer` and `ByteInt` have a label of their own in the profile
  (amendment 1, G2-16), so that binary data becomes text only through `text_of_bytes`, as
  untrusted text (CWE-704). The environment and secrets are lowered: the variables that a program
  may read are written in the document (CWE-200, CWE-862), and all that can be asked of a secret
  is its length and whether it is the same as another text. `StandardOutput` is lowered with an
  operation for each format, and `JsonText`, `url()`, `sql_query` and `run` are lowered too.
  Policies, grants, protected functions and sensitive structs are lowered, and the validator
  checks that every protected function begins by comparing its arguments with the grant (CWE-639)
  and asking the policy again (CWE-367). A `linear struct` is lowered to a linear record, whose
  values the validator proves are released exactly once (CWE-772, CWE-1341, CWE-672). The compiler
  itself lowers whole: run in the evaluator it writes, byte for byte, the C that the built
  compiler writes for the programs tested, and the same native program (`make ccam-compiler`, step
  2.13). The evaluator no longer measures the whole heap at every allocation unless it is asked
  for the peak. C source text there is made only by one pinned module, of whole C tokens (CWE-94),
  and only that one program, pinned by its digest, may treat a number computed from input as its
  own. In a C build, text that `stdout_write()` wrote no longer comes out before what `print()`
  wrote earlier. No production program uses CCAM yet: the native compiler does not go through CCAM
  until step 3. `hash()` and the password builtins are lowered too: they run Seachest's own
  source, each file of it pinned by digest.
