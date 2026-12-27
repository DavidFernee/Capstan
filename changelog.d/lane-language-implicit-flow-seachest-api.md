- Seachest has secret handles for key schedules (`SeachestSecret`, IMPLICIT-FLOW-V0.1 step
  3b-3a-1): `seachest_hkdf_secrets`, `seachest_hmac_secret`, `seachest_aead_key_from_secret`,
  `seachest_aead_key_derive`, `seachest_kem_encapsulate_secret`, `seachest_kem_decapsulate_secret`,
  `seachest_secret_copy` and `seachest_secret_zeroise` derive keys from keys without any key
  leaving the module as bytes. Each secret has a usage fixed when it is made (Root, Chain, Header,
  Message, Shared), and each service takes only its own, so the same bytes never key two
  primitives, and each output's usage, length and position are bound into its own derivation
  (an HKDF-Expand or HMAC input suffix, `docs/seachest/GUIDE.md`), so different requests never
  give the same bytes; every AES key a handle makes from a secret counts on one GCM invocation count, so no route to
  the same key bytes restarts it; a known-answer
  test handle serves none of these services outside `--seachest-tests`; lengths are exact (32 or 48 bytes, a header key 32, no truncation or padding);
  secrets cannot be compared, ordered, printed or read; `seachest_zeroise` wipes every secret
  its handle made, and a secret is refused after its own or its module's zeroisation and on any
  other handle. `seachest_secret_import_for_test` is refused without `--seachest-tests`, so no
  program can make a hard-coded key into a secret. The additions are additive: no existing
  service changes. Seachest's files are on a transitional list that may drop and re-add labels
  (decision 1 of 14 December 2026), and `tests/implicit_flow/shrink.py` requires that list and
  the unmigrated list only to shrink.
