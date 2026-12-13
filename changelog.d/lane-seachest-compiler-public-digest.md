- The compiler goes through Seachest's public interface (decision 12, 13 December 2026). Its three
  uses of SHA-256 (pinning Seachest's files, checking its privileged modules' pins, sealing native
  images) call `seachest_sha256` on one digest-only handle per run (`compiler/digests.cap`) instead
  of the internal `sc_sha256`, and any error from Seachest stops the compiler with Seachest's
  reason. `PRIV_SEACHEST_INTERNAL` and the Makefile's `PRIV_SEACHEST_COMPILER` are removed (bit 8
  is not reused), so no production build reaches Seachest's internals; `--privileged-tests` grants
  `PRIV_ALL` only. The compiler, its language server and the native drivers are now built with
  `lib/seachest/api.cap`, and stage 0 accepts `private` declarations. The native compiler carries
  Seachest, so its first digest runs Seachest's integrity test over its own image. Compiled output
  is unchanged: both fixpoints hold and native images' sealed digests are byte-identical.
- Seachest: `seachest_open_digests()`, a digest-only handle. It runs the integrity test and the
  digest self-tests like `seachest_open()` but has no noise source and no DRBG. It serves
  `seachest_sha256` and `seachest_digest` (and status, self-test and zeroise); every other service
  refuses it with an error, without entering the error state, both at the self-test gate (any
  algorithm but SHA-2 and SHA-3) and at the DRBG's only entry point, so a new service cannot serve
  it by omission. Its digests are approved on the same terms as `seachest_open()`'s. The policy
  manifest gains the service `open-digests`, and the security policy and guide describe the handle.
