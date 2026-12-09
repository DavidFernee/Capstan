- **Fixed: the independent proof checker accepted a forged proof of `|- q` for a free boolean `q`.**
  `lib/hol/replay.cap` never required a term from a proof file to be closed, so INST took a loose
  bound variable as a replacement and the binders it was put under captured it; a bound variable
  could also have a type other than its binder's. Every term node now carries the set of its
  loose bound variables with their types, computed where the node is made, which also refuses an
  abstraction whose body has index 0 at another type than the binder's and any combination or
  abstraction whose type is not what its parts give. A term from the file must be closed wherever
  it enters a rule, a definition or the stated conclusion and hypotheses, and every theorem is
  checked, as it is derived, imported or kept, to be closed terms of type `bool`. Found by an
  independent review; present in `main`; no kernel bug was needed. The kernel is unchanged.
- **Fixed: two different defined types could be one node in the checker.** The lookup key of a
  type was `kind|name|entry|arguments` with the name as written, so `(ind, X)a` of one type entry
  and `(X)a|1` of another shared a key, and one type's representation function applied to the
  other's values; a 110-line file with every term closed proved `|- q` through it. The keys of types and terms are now one to one (the name with its length, the
  arguments with their count).
- **Changed: the checker's state is opaque.** `Replay`, its theorems, entries and nodes, and
  `Checkpoint`, were plain exported structs: another file could drop the hypothesis of a checked
  `p |- p` and have later proofs cite `|- p`. They are now `opaque`, and `replay.cap` exports only
  `replay_new`, `replay_check`, `replay_cert`, `replay_cert_keep`, `replay_statement` and
  `replay_fields` (formerly `fields`); `step`, `bound`, `ap`, `lam`, `mk_eq`, `dest_eq`, `dom`,
  `rng`, `loose` and `at_line` are no longer exported. A `Checkpoint` is read through
  `checkpoint_replay`, `checkpoint_base`, `checkpoint_certs`, `checkpoint_lines`,
  `checkpoint_steps`, `checkpoint_kept`, `checkpoint_failure_count` and `checkpoint_failure`, and
  its mark base set with `checkpoint_set_base`.
- **Changed: smaller things in the same checker.** A number with a leading zero is rejected; an
  empty line is rejected (the serialiser pads a refused proof with `!` lines instead); a refusal
  line's text is given back printable, with control bytes and bytes from 127 up as `\xNN`. A proof
  that uses a type defined twice with different abstraction and representation constants, which
  the checker cannot hold as one type, is refused by the serialiser in words instead of being
  rejected by the checker as an ill-formed node. Tests: `lib/hol/replay_forge_tests.cap` (forged
  files written by hand, each with an accepted control) and new checks in `tests/run.sh`.
