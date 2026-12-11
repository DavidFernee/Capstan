- SipHash (map keys, C runtime): the six per-variable `cap_wipe` calls in `cap_siphash` are
  replaced by one clear at the end of the call, by David's decision of 10 December 2026 that this
  is done only if a test proves it leaves strictly less key material behind. The new
  `test_siphash_residue` unit test runs the hash on a stack it owns, captures the registers
  straight after, and counts key and state words: the old wipes left 131 across seven builds
  (GCC and Clang at `-O0`, `-O2`, `-O3`, and GCC with ASan), the new clear leaves none in any. The
  strings benchmark falls from 3,273 M to 2,451 M instructions (2.39× to 1.79× of C). See
  `docs/architecture/RUNTIME-PERFORMANCE-V04.md`.
- Maps (C runtime): the structural invariants are checked once at the start of each operation, as
  before, with the range conditions merged into unsigned comparisons; the key's null check is made
  where the key is dereferenced rather than at every probe, and the repeated checks are kept in
  `CAP_MAP_VERIFY` builds, which the unit tests now also run. A new unit test breaks each of the 16
  invariants on its own and requires every kind of operation to stop.
- Lists (C runtime): `push` tests on its inline fast path only what the store needs (list and
  storage present, `0 <= len < cap`), and makes the full header check with growth out of line, so
  every corrupt header still stops the program. The arrays benchmark falls from 232 M to 205 M
  instructions.
- Maps (C backend): `if (let c = m.get(k))` followed by `m.set(k, v)` in either branch now hashes
  and probes once. The lookup is recorded in a probe on the stack, and the set uses it only for the
  same map object, the same key object and an unchanged map version (bumped by every insertion,
  removal, compaction and re-indexing), otherwise it is an ordinary set; an ordinary insertion
  also reuses the empty slot its lookup found. The strings benchmark falls from 2,430 M to 1,906 M
  instructions (1.78× to 1.39× of C).
- Language: `new List<T>(n, v)` makes a list of `n` elements, each `v` (`n` evaluated first); a
  negative `n`, or one beyond the limit on one list, stops with CWE-789. Specified in `spec/`
  (§6.7, §13.4, the grammar, Annex B, examples) and `docs/SPEC.md`, and implemented in both
  backends and stage 0. `bench/arrays.cap` uses it, like for like with the C reference's
  `calloc` (205 M to 72 M instructions, 1.01× of C); the push-filled program is kept as
  `bench/arrays_push.cap`.
- Range prover: a list made by `new List<T>(x + c, v)` has at least `x + c` elements for the rest
  of its block when nothing there may shrink a list, and a condition between fixed variables
  gives `i <= x + off`; together they prove indexes such as the sieve's `composite[p]` with
  `p <= n` against `n + 1` elements. New tests show which accesses are proved and that an index
  one past the end keeps its check.
- `bench/run.sh` also runs the native backend (Linux x86-64), checks its output and gates each
  benchmark at its own limit: 1.5 times the worst wall-time ratio measured on 10 December 2026
  (alloc 7, arrays 8, arrays_push 9, calls 8, fib 7, strings 20). The C backend's limit is
  unchanged.
- Range prover across calls: the midpoint `lo + (hi - lo) / k` is known to lie between `lo` and
  `hi`, and division by a positive divisor has a range for any dividend, so a binary split's
  parameter ranges stay bounded through the call-site fixpoint. Exported functions and anything
  with a `$` name (generic instances, interface methods, closures) get no caller-derived facts.
  `bench/calls.cap` falls from 923 M to 739 M instructions (1.57× to 1.26× of C); the final `+` of
  two recursive results keeps its check.
- `new List<T>(n, v)` has the same limit on `n`, 2^44, in the C runtime, the native runtime and
  stage 0 (Annex C.2), with boundary tests on all three; stage 0 stops with CWE-400 instead of a
  Python `MemoryError` when the list does not fit.
