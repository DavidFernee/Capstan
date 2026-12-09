- **Runaway recursion in tail position stops with CWE-674 on the C backend at every optimisation level**: with
  `gcc -O2`/`-O3` or `clang -O1` and above, `int f(int n) { return f(n); }` ran for ever, because the C compiler
  turned the call into a jump and the stack guard was never reached. `runtime/capstan_rt.h` now keeps every call
  in generated code a real call (an `optimize` pragma for gcc, the `disable_tail_calls` attribute for clang), so
  it holds however the C is compiled; `make` and `bin/capstan` also pass `-fno-optimize-sibling-calls`.
- **Output printed before a stack-overflow stop is no longer lost**: with standard output going to a pipe or a
  file, a program stopped by CWE-674 lost everything it had printed (an audit line, say), on both backends; other
  stops kept it. The C runtime now keeps printed text in its own buffer and writes it out with `write` alone,
  including from the stack guard's signal handler; the native runtime flushes on its stack-limit stop.
- **`Map.remove` takes constant time** on both runtimes (CWE-407): each removal moved every later entry and
  rebuilt or rescanned the whole index, so emptying a map key by key was quadratic (8,000 keys: 11 to 16 billion
  instructions; now 20 to 62 million). A removed entry is marked dead and squeezed out when half the entries are
  dead; each key's SipHash is kept, so growth and compaction hash nothing and a probe compares hashes before
  strings. Insertion order, `keys()` and every other result are unchanged.
- **Native runtime: `read_line`, `escape_log` and `escape_html` no longer allocate a string for every byte**:
  a megabyte of untrusted input needed 21 MB of heap (a twenty-fold amplification) and 135 to 675 instructions a
  byte. They now take slices of the input between the bytes that need escaping (`read_line` slices the input
  buffer up to the newline), return text that needs no escape as it is, and join long results in blocks, so
  memory stays close to the size of the result. The results are byte for byte the C runtime's.
- **Native runtime: the heap limit and the address space behave as in the C runtime.** Start-up failed with
  "out of memory" for every `CAPSTAN_MAX_HEAP` below about 132 KiB, because the runtime's two 64 KiB I/O buffers
  and its reading of the environment came out of the program's heap; they no longer do, and a program that
  exceeds a tiny limit stops with CWE-400 (status 101), as on the C backend. When the address space refuses the
  heap (for example under `ulimit -v`), start-up reserves less (now also when only the bitmap or the mark stack
  is refused, and down to 1 MiB instead of failing below 64 MiB); a program that then runs out stops with
  `capstan: out of memory`, status 102, where it used to report the limit as exceeded: a physical cause is never
  reported as the quota.
