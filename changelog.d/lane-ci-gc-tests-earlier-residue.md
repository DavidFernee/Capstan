- The Rule 1 block of the runtime unit test `test_gc_generational_policy` now allows for what earlier tests left
  live. Now and then a stale stack word keeps `test_gc_reuse_released`'s 700,000-string list (about 53 MB)
  alive, and the block's minor collection was then promoted to a full one. This failed CI on `main` on
  15 December and in an integration train on 21 December. In ordinary runs the check is unchanged.
