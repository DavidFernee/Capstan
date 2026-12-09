- **Changed: a replayed theorem is now shown to be the kernel's theorem, without the serialiser.**
  The independent checker compares the theorem it re-derives with the statement the proof file
  gives, and the serialiser writes the file, so "ok" meant only that the file's statement is a
  theorem: a serialiser that wrote a right proof of another theorem would have had it counted as
  a replay of the kernel's. `replay_statement()` in `lib/hol/replay.cap` now writes out the theorem
  the checker derived, from its own nodes; `thm_statement()` in the new `lib/hol/thm_stmt.cap`
  writes out the kernel's theorem from the kernel's read-only views, sharing no code with the
  serialiser or the checker; and the two are compared byte for byte. The written form carries
  every name with its length and every defined constant and type with its definition, so two
  different statements are never written alike. `checkpoint()` makes the comparison before it
  seals and refuses to seal on a difference, `replayed()` makes it again for a sealed theorem,
  and the replay tests make it for every theorem they replay and for the release theorems after
  the slice. Tests: `lib/hol/replay_bind_tests.cap`, where a proof file altered by hand to state
  another theorem its proof derives is accepted by the checker and caught by the comparison.
  `docs/architecture/HOL-KERNEL.md` now says what a serialiser mistake can and cannot do, and what
  is trusted. The kernel is unchanged.
