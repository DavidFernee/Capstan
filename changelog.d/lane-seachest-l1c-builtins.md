- `hash()`, `hash_verify()`, `hash_password()`, `verify_password()` and `needs_rehash()` now
  compile to calls into Seachest (`lib/seachest/builtins.cap`) in both backends, with record
  formats and scheme tables unchanged. Each call runs the known-answer self-tests of the
  algorithms it uses and stops the program if one fails; password salts come from Seachest's
  HMAC_DRBG, seeded through the SP 800-90B health tests. The compiler adds Seachest to programs
  that call these builtins, from a built-in copy (`compiler/seachest_embed.cap`, kept identical
  to `lib/seachest/` by `tools/seachest/embed.py --check`) when the program does not load
  Seachest itself. The legacy copies are retired: `lib/crypto.cap`, the `rt_c_*` code in
  `lib/native/rt.cap` and the C SHA-256/HMAC/PBKDF2 in `runtime/capstan_rt.h`; no
  cryptographic primitive remains outside `lib/seachest/`. PBKDF2-HMAC-SHA-256 gained a
  word-level inner loop, so password hashing is slightly faster than before in both backends.
- `tests/crypto/builtins_reference.py` checks the builtins against Python's hashlib in the C and
  native builds (hash() of 231 lines up to one million 'a's, hashlib password records at full
  cost, 14 malformed records each with a fixed outcome), since comparing the two builds now
  compares one Seachest with itself.
- Shackle's SHA-256 goes through Seachest's API with the relying party's module handle
  (`rp_policy(m, rp_id, origins)`); a module in its error state rejects the ceremony at a new
  "crypto" step (tested with a zeroised module in `tests/shackle/check_verify.py`).
