- Two runtime unit tests, `test_gc` and `test_gc_generational_policy`, now allow for what earlier tests left
  live. A stale stack word now and then kept a large structure from an earlier test alive (the 100,000-key
  map's 4 MiB index, or `test_gc_reuse_released`'s 700,000-string list), which failed their checks
  intermittently, on `main` on 15 December and in an integration train on 21 December. In ordinary runs the
  checks are unchanged.
