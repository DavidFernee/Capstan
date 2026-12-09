- Nightly run: the compiler mutation gate builds the same mutants all week. Its seed is the ISO
  year and week in UTC (`202650` for 2026-W50) instead of a fresh random number each night, so a
  failure can be run again; `MUTATION_SEED=N` overrides it, and the report's first line and
  `tests/run.sh` name the seed used. The sample is the first 24 sites that compile in the order of
  SHA-256 of the seed and each site's key, so it is the same on every machine and Python version,
  and an edit to the compiler changes it only at the sites it touches. See
  `tests/mutation/README.md`.
- Mutation testing now mutates `compiler/seachest_embed.cap` and `compiler/seachest_pin.cap`
  (the compiler's built-in copy of Seachest and the check of a program's own copy against it),
  which were built into every mutant but never changed. Three oracles are new: each mutant's
  built-in copy must be what `tools/seachest/embed.py` writes (`embed.py --check FILE`) and
  `tests/unit/seachest_builtins_integrity.py` must pass; the host-directory programs in
  `tests/fs` must compile; and, on x86-64 Linux, `tests/unit/native_path_names.py` must pass
  (it takes the compiler to test as an optional second argument).
- `tests/unit/seachest_builtins_integrity.py` alters each of Seachest's 27 files in turn in an
  otherwise unmodified copy and requires the compiler to refuse it by name (CWE-494). Fourteen
  of those files are held to their text by the pinned SHA-256 alone, which nothing tested one
  file at a time.
- A mutation campaign stops if a target file is not a module mutants are built from or has no
  mutation sites, and `tools/assurance/test_mutation_campaign.py` fails if the gate names a file
  that has gone or if a mutation operator or a function named by a line-deletion pattern matches
  nothing any more. Three of the five functions the range-fact pattern named matched no line:
  `mark` is gone, and every call of `rg_declare` and `bound` is inside a one-line `if`, which a
  new pattern now deletes (five sites).
- 56 new tests, from working through the 18 recorded survivors and the samples of the weekly
  seeds 202650 to 202653. Among the behaviour nothing tested: `escape_c()` was never compiled and
  run (a mutant that emitted no call to it survived); a `<z...>` tag's unquoted attribute; `?`
  after a negation; type arguments on a function, struct or enum that takes none; a private
  enum used from another file; routes that are prefixes of one another; the exact nesting limit;
  credentials assigned rather than declared; and ways of rebuilding text from untrusted
  bytes (through an assigned string, a second helper, a parameterless return chain, an insert
  position, an early exit under a branch on outside data).
- `tests/mutation/known-survivors.txt`: eight of its 18 entries are deleted, killed by the new
  tests. Every entry now says whether it is `equivalent:` (and why) or `accepted:`; the two
  accepted ones name a defect in the laundering analysis that the mutant would hide.
