- Seachest's DRBG is now CTR_DRBG with AES-256 and the derivation function (SP 800-90A
  §10.2.1), replacing HMAC_DRBG, as the strict ASD list requires (CRYPTOGRAPHIC-ADMISSIBILITY
  §1.2). Callers are unchanged. The self-test uses NIST's ctrDRBG sample; the ACVP
  registration, harness, NIST and local vector sets, the L2 stage test, the zeroisation test
  and the policy manifest follow, with HMAC_DRBG recorded as retired. The native build
  answers all 30 of NIST's in-scope ctrDRBG sample tests.
