- Seachest L5 (part 2): ML-KEM (FIPS 203) in `lib/seachest/mlkem.cap`, internal to the module:
  KeyGen_internal, Encaps_internal and Decaps_internal with implicit rejection, the input
  checks of FIPS 203 §7.2 and §7.3 (encapsulation-key modulus check, decapsulation-key hash
  check, lengths), a constant-time NTT, compression and ciphertext comparison and selection.
  ML-KEM-1024 is the parameter set Seachest uses; 512 and 768 are also defined. `tests/seachest/l5-pqc/check.py`
  runs a selection of the NIST ACVP ML-KEM keyGen and encapDecap vectors (AFT and VAL), a
  cross-check against Python `cryptography` and negative cases.
