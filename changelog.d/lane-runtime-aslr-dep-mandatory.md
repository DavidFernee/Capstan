- ASLR and DEP are mandatory (decisions 4 and 5 of 15 December 2026): every program built with the C
  runtime, the toolchain included, checks its process before `main` and refuses to run (status 104,
  `capstan: refusing to run: ...` on standard error) when ASLR is off (`setarch -R` or any personality flag outside an allow-list, a debugger,
  `randomize_va_space` other than 2, an executable that is not position-independent or was not slid),
  when any memory is both writable and executable or the stack is executable, or when any loaded
  object, a preloaded library included, lacks DEP. What cannot be established is refused
  (`runtime/capstan_platform.h`; Linux and macOS). The stable-core specification states the rule in
  §15.1, with the reference implementation's choices in Annex C and the native backend and stage 0
  recorded in Annex E. Tested by `tests/platform/aslr_dep.py`.
  Each parser is tested on its own (`tests/platform/test_platform.c`), and
  `tests/platform/mutate_checks.py` shows that removing any check makes that test fail. Code that
  runs before the check (`LD_PRELOAD`, `LD_AUDIT`, IFUNC resolvers) and the native routes without one
  are recorded in Annex E.
