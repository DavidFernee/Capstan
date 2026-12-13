- The compiler goes through Seachest's public interface (decisions 12 and 13, 13 December 2026).
  Its three uses of SHA-256 (pinning Seachest's files, checking its privileged modules' pins,
  sealing native images) call `seachest_sha256_unapproved` (`compiler/digests.cap`) instead of the
  internal `sc_sha256`, and any refusal stops the compiler with Seachest's reason. The compiler
  includes only `lib/seachest/sha256.cap`, `sha256_public.cap` and `sha256_kat.cap` of Seachest.
  `PRIV_SEACHEST_INTERNAL` and the Makefile's `PRIV_SEACHEST_COMPILER` are removed (bit 8 is not
  reused), so no production build reaches Seachest's internals; `--privileged-tests` grants
  `PRIV_ALL` only. Compiled output is unchanged: both fixpoints hold and native images' sealed
  digests are byte-identical.
- Seachest: `seachest_sha256_unapproved(msg)`, a handle-free digest in its own public file
  (`lib/seachest/sha256_public.cap`, beside `api.cap`). It needs no handle, DRBG, entropy source or
  integrity test and does not load `api.cap`; before each digest it refuses in the process-wide
  error state, runs SHA-256's known-answer test (a failure enters the process-wide error state)
  and checks the input as `seachest_sha256` does, then returns `sc_sha256`'s digest as
  `SeachestUnapprovedDigest.Ok(digest)`, which has no approved field (it is never approved). It
  outputs data without the integrity test, as the test handles do in test builds; the security
  policy states both (§10, §13). The compiler's sealed reference digests come from it. Its failure-test service is gated like the others (CWE-489). The checker's
  public files are now `api.cap` and `sha256_public.cap`.
- Seachest: `seachest_open_digests()`, a digest-only handle. It runs the integrity test and the
  digest self-tests like `seachest_open()` but has no noise source and no DRBG. It serves
  `seachest_sha256` and `seachest_digest` (and status, self-test and zeroise); every other service
  refuses it with an error, without entering the error state: `seachest_ready` refuses the handle
  whatever it is asked (no self-test included) and only the digest services opt in
  (`seachest_ready_digest`), and the DRBG's only entry point refuses it too. Its digests are approved on the
  same terms as `seachest_open()`'s. The policy manifest gains the services `open-digests` and
  `digest-unapproved`; the policy check reads both public files.
