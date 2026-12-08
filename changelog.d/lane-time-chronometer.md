- Chronometer (`lib/chronometer/chronometer.cap`), Capstan's first time library: `Duration`
  (0 to 1000 years, in milliseconds), `Instant`, a `Clock` capability over the `host_clock()`
  handle (no ambient time), a deterministic `TestClock` whose holder alone can move time,
  `Deadline` for timeouts (fails closed to "expired") and `Embargo` for not-before delays (fails
  closed to "still in force"). Arithmetic that could overflow returns `none` instead of stopping,
  and instants of different clocks never compare. Tested with `capstan test` and a scenario that
  both backends must print identically (`tests/chronometer/`). No compiler or runtime change.
