- Seachest's known-answer-test handle, `seachest_open_known_answer_test(entropy, nonce)`, is now a
  test service (CWE-489), like `seachest_open_for_failure_test`: only pinned tests built with
  `--seachest-tests` by the test toolchain may open it, and a production compiler refuses every
  call. Before, any program could open it and so make keys, nonces and IVs from a DRBG seeded with
  its own bytes (CWE-330, CWE-338), with no integrity test. No production code or library used it.
  The five Aldis known-answer tests, which need it for reproducible keys, are pinned in
  `PRIV_SEACHEST_TESTS` and built with `capstan-test --seachest-tests`. New refusals in
  `tests/seachest/check.py` and `tests/unit/privileged_modules.py`; the security policy (§2.1, the
  state table, item 8) and guide say so.
