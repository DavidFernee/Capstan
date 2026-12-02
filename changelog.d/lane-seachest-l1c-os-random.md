- New builtin `os_random_bytes(n)` (1..256 bytes of operating-system randomness), callable only
  from `lib/seachest/`, in the C and native runtimes and stage 0. Seachest 0.3.0 seeds its
  HMAC_DRBG from it through the SP 800-90B start-up and continuous health tests and SHA-512
  conditioning, and reseeds the same way, so `seachest_open()` now gives an approved handle that
  generates keys, signs, seals and encapsulates; a stuck noise source enters the error state.
