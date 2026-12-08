- Seachest: `seachest_kdf`, the SP 800-56C Rev. 2 one-step KDF with SHA-384, Capstan's
  key-derivation function under the strict ASD list (CRYPTOGRAPHIC-ADMISSIBILITY §1.2). The
  key-establishment services now derive with it for every kind (the hybrid's Z ‖ T included),
  with "v2" labels in the fixed info; HKDF is no longer used inside the module and remains only
  as the withdrawn `seachest_hkdf` service until its users move. New self-test, KDA OneStep
  registration, NIST and local vector sets, approval cases and policy manifest entries.
