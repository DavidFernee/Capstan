- **Capstan has no passwords.** The builtins `hash_password()`, `verify_password()` and
  `needs_rehash()` are removed, as David decided on 8 and 13 December 2026. Calling one is
  `error[CWE-309]`, and their names stay reserved. People sign in with a passkey or a security key;
  Shackle (`lib/shackle`) is the library for it, and is not finished. `hash()` and `hash_verify()`
  are unchanged.
- **Seachest no longer has PBKDF2.** `seachest_pbkdf2()`, its self-test, its ACVP registration and
  its entries in the policy manifest and the documents are gone. No other service used it.
- **A web page may not ask for a password.** Joining `<input type="password">` into `Html` is
  `error[CWE-309]`, however the word is written, and computed text may not choose the type of an
  `<input>`. The design documents already said so; the compiler now does it. A page may
  also no longer carry another page in an attribute (`srcdoc`, or a frame address such as `data:`):
  `error[CWE-79]`.
