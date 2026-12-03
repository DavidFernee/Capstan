- `tests/seachest/zeroise/` observes zeroisation in the process's memory. While a known-answer
  handle and imported HMAC and AES-256 keys are in use, they and the DRBG's Key and V are
  found in memory (as Capstan's byte lists hold them, and packed); after the zeroise services
  and a collection, none of them is found in those forms, nor the HMAC key's padded forms
  and chaining values. In the native build the caller's freed entropy and nonce lists are
  wiped too. AES round keys, GCM's H and the DRBG's HMAC states are not searched for. Both
  builds run it on Linux (x86-64 and AArch64).
