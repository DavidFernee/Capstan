- Seachest's hash and password builtins have an approved-service indicator (FIPS 140-3
  IG 2.4.C; third audit M-4): `seachest_builtins_approved()`, called after a builtin, is true in a
  native build whose integrity test has verified, with the module not in the error state and no
  builtin having served outside the CAVP registration (a sticky process flag, bit 4), and always
  false in a C build. The Security Policy and guide document it.
