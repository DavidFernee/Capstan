- Seachest: an approved path from key establishment to authenticated encryption.
  `seachest_kem_encapsulate_aead` gives the sender an AES-256-GCM key that never leaves the
  module, whose seals it counts and reports approved; `seachest_kem_decapsulate_aead` gives
  the receiver the same key for opening only. The key is derived under its own HKDF salt, so
  no service gives it out as bytes. Since the third audit's fixes, sealing under a key
  imported from `seachest_kem_encapsulate`'s bytes is not approved.
