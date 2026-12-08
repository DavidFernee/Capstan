- Seachest's DRBG is now CTR_DRBG with AES-256 and the derivation function (SP 800-90A
  §10.2.1), replacing HMAC_DRBG, as the strict ASD list requires (CRYPTOGRAPHIC-ADMISSIBILITY
  §1.2). Callers are unchanged. The self-test uses NIST's ctrDRBG sample; the ACVP
  registration, harness, NIST and local vector sets, the L2 stage test, the zeroisation test
  and the policy manifest follow, with HMAC_DRBG recorded as retired. The native build
  answers all 30 of NIST's in-scope ctrDRBG sample tests.
- Seachest: no ECB mode anywhere in the module or its tests. The CTR_DRBG test oracles now use
  CBC-MAC, CBC and CTR, the modes the standard is written in, and a new test
  (`tests/seachest/no-ecb`) refuses ECB in Seachest's Python, its CAVP registration and its
  function names, and lets only GCM, key wrap, CMAC and CTR_DRBG call the AES block cipher.
