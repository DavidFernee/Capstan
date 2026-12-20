- Seachest's known-answer-test handle, `seachest_open_known_answer_test(entropy, nonce)`, is now a
  test service (CWE-489), like `seachest_open_for_failure_test`: only pinned tests built with
  `--seachest-tests` by the test toolchain may open it, and a production compiler refuses every
  call. Before, any program could open it and so make keys, nonces and IVs from a DRBG seeded with
  its own bytes (CWE-330, CWE-338), with no integrity test. No production code or library used it.
  The five Aldis known-answer tests, which need it for reproducible keys, are pinned for the test
  services alone (new `PRIV_SEACHEST_TEST_SERVICES`, 128: not Seachest's internals, clock or
  jitter controls) and built with `capstan-test --seachest-tests`; what they run of Aldis is pinned
  in the test table only, without privilege. `tests/seachest/test-handles/check.py` finds every
  public `api.cap` function that makes a handle or reaches a test handle or a caller-seeded DRBG,
  and requires each to be a production constructor or a test service the checker refuses.
- A route's loader and handler are now held to the module boundary, as a call is: a Seachest
  internal (`handle sc_sha256`, CWE-284) or test service (CWE-489) named there was accepted, and
  served across the boundary. New rejects in `tests/seachest/check.py` and
  `tests/reject/route_private_*.cap`. New refusals in
  `tests/seachest/check.py` and `tests/unit/privileged_modules.py`; the security policy (§2.1, the
  state table, item 8) and guide say so.
