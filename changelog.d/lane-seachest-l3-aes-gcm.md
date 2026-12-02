- Seachest L3: AES-256 (`lib/seachest/aes.cap`, FIPS 197, forward cipher only) and AES-256-GCM
  (`lib/seachest/gcm.cap`, SP 800-38D, 96-bit IVs and 128-bit tags only), both internal to the
  module. AES is bitsliced (the Boyar-Peralta S-box circuit, four blocks at a time, no table);
  GHASH multiplies bit by bit with masks; open verifies the tag in constant time before it
  decrypts and returns no plaintext on failure. Text and associated data are bounded at 64 MiB.
  `tests/seachest/l3-aes-gcm/check.py` runs every 256-bit-key ACVP-AES-ECB AFT case and the
  encrypt Monte Carlo test, every CAVP AES-256-GCM case with a 96-bit IV and 128-bit tag, the
  GCM spec's test cases 13-16, and bit-flip and length negative tests.
