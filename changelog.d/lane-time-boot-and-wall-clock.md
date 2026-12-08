- Host clocks: `host_boot_clock()` → `BootClock?` with `boot_clock_now_ms(c)` (`CLOCK_BOOTTIME`:
  monotonic, and it keeps counting while the machine is suspended), and `host_wall_clock()` →
  `WallClock?` with `wall_clock_read(c)` → `Tainted?` (milliseconds since 1970 as untrusted text,
  since whoever can set the clock chooses it). Like the other host issuers, they are Linux only
  and callable only in `main` or a test (CWE-250); a closed handle reads as an error or `none`.
  Both backends: the C runtime and `lib/native/rt.cap`, through a new `clock_gettime` intrinsic in
  `compiler/native.cap` that refuses readings from the year 2242 on rather than wrap.
  Re-pins the #871 evidence and theorem: `rt:stack_overflow` moves to 0x419ab1.
- Chronometer: `clock_boot(BootClock)` (its own clock domain), `Accrual` (elapsed time that
  survives a restart and can only grow by time the program saw pass, for Aldis's multi-day device
  activation delay) and `WallTime` (calendar time as a bounded, untrusted claim that never becomes
  an `Instant`, `Deadline` or `Embargo`).
