- Environment variables are a capability (docs/proposals/ENV-CAPABILITY-V0.1.md): `host_env("NAME1,NAME2")`
  issues an `Environment` only in `main` or a test (CWE-250), naming by literal the variables it grants
  (portable names, no wildcard, CWE-732); `env_get(e, "NAME", max)` returns `Tainted?` (CWE-20), `none`
  when unset and `""` when empty, with an explicit bound (CWE-789). A read of a variable no `host_env`
  grants is refused at compile time and one the given Environment does not grant stops the program
  (CWE-862). `host_env` gives `none` in a set-ID process. Nothing sets or unsets a variable (CWE-426,
  CWE-427). `Environment` is Move. C and native backends and stage 0, with an agreement test.
- `secret_env()` is callable only in `main` or a test (CWE-250, CWE-526), and a name it reads may not
  also be granted by a `host_env()` (CWE-200). Its name must be a portable name (CWE-732), so that
  `secret_env("APP=X")` cannot read `APP` through getenv's `APP=X=...` match, and it gives none in a
  set-ID process. Every existing caller was already in `main` or a test.
