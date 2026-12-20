- Runtime unit tests: `scrub_stack` in `tests/unit/test_runtime.c` now really clears the stack. Its
  `memset` on a cast-away-volatile local was deleted by gcc and clang at `-O1` and above, together
  with the recursion, so stale stack words could keep objects alive under conservative scanning;
  it now stores through `volatile` elements and pins the frame with an empty `asm`. The
  register-clearing helpers `collect_clean` and `gen_minor_clean` also clear x19-x28 on aarch64,
  and `test_gc_large_secret_mapping` scrubs the stack from its own frame before collecting. This
  removes the intermittent failure of that test on macOS arm64; no assertion is changed.
