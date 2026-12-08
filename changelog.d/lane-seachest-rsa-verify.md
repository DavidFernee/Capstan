- Seachest: RSA signature verification only (stage L8, ID-D7), until the end of 2030.
  `seachest_rsa_verify` checks PKCS#1 v1.5 and PSS signatures with SHA-256, SHA-384 or
  SHA-512 under 2048- to 4096-bit keys, and is approved at 2048, 3072 and 4096 bits. It is
  built on a new module-internal big-number library (`lib/seachest/bignum.cap`: Montgomery
  arithmetic and exponentiation by a public exponent, for odd moduli up to 4,096 bits). Also
  added: an RSA self-test, an RSA sigVer registration, NIST's sample and a local SHA-2 set,
  bignum and RSA tests, and policy manifest entries.
