- Seachest: a build compiled with `--seachest-tests` (Seachest's own tests, and the compiler)
  reports no result as approved, the builtins' indicator included, since it can reach the
  module's internals and test services. The new `seachest_test_build()` builtin, callable only
  from `lib/seachest/`, becomes a constant when the program is compiled.
  `seachest_approved_for_test()` and `seachest_builtins_approved_for_test()` let Seachest's
  tests follow what a validated build would report. The compiler now recognises Seachest's
  test services (CWE-489) by their declaration rather than by a diagnostic's text.
