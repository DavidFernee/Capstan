- Seachest's integrity test (design stage L6): the native backend emits Seachest's functions as
  one contiguous block and seals its SHA-256 into the executable; `seachest_open()` and the hash
  and password builtins check it once per process, before any service, and a mismatch enters the
  error state for the process. `seachest_status()` reports the result (`integrity`); a C build,
  which is not the validated module, reports it as not applicable.
