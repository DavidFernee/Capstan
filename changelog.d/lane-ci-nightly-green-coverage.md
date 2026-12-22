- Coverage gate (`tests/coverage.py`): workloads for features merged since late November, which had
  tests in `tests/run.sh` but none in the coverage run. The concurrency query flags (`--blocks*`,
  `--const-reads*`, `--sendable` misuse) and the blocks and constants-confined tables;
  `tests/unit/path_names_agree.py` with the instrumented compiler; an instrumented production
  compiler (`build/stage3.c`), which must refuse the test options, merged into the compiler group;
  `tests/fs/fs_names.py` (folding lookups simulated), `tests/fs/fs_ops.py --walk --no-rename2`,
  `tests/unit/csource_tokens.py` and `tests/crypto/password_schemes.py` with the instrumenting C
  compiler; and generational verification of the GC programs at stress 1, 3 and 50. Each new
  workload fails if its driver reports that it skipped part of its work. Floors unchanged.
- New tests for checker paths no test reached: typed HTML attribute values and errors, linear
  fields after release or move, policy witnesses the compiler cannot evaluate, labelled lists
  (insert, filled lists), canonical iteration through a match or a block, Seachest-internal
  builtins, routes and access conditions, interface impls, paths, `env_get()` in tests, ignored
  results in generic bodies, deep CSource text, and long chains in `--blocks-as-actor` reasons
  (`tests/blocks/long_chains.cap`, also checked by `tests/run.sh`).
- Checker: branches no input can reach are removed (the "some path" mode of the results analysis,
  and the struct-method branches of four analyses, which run after every such call has become a
  plain call); behaviour is unchanged on every test program. Two diagnostics are corrected:
  `--blocks-as-main-new` with a missing function names its own flag, and a `run()` argument nested
  more than 64 joins deep is refused as nested too deeply to read, not as holding a NUL.
- New `tests/unit/runtime_faults.py` (in `tests/run.sh` and the coverage run): the C runtime's
  status when standard output is full, when `unlinkat()` or `mkdirat()` fail under a seccomp
  filter, and its stop (103) without `/dev/urandom` in a mount namespace; a fault that cannot be
  set up fails. New `tests/unit/sendable_fail_closed.cap`: types the sendable classification does
  not know are NotSendable. `tests/unit/policy_budget.py` takes the policy-budget cases out of
  `tests/run.sh` so the coverage run can use them too.
- Language server: a `netIpv4` initialization option, as `capstanc --net-ipv4`, so a project built
  with the IPv4 network family is checked in the editor as the compiler checks it. The agreement
  test (`tests/lsp/sessions.py`) passes it for files whose `// flags:` line holds `--net-ipv4`.
