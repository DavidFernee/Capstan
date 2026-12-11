# Environment-variable capabilities, v0.1

*Status: implemented on `lane/runtime/env-capability` (11 December 2026), not yet stable. Part of
v0.6, "capability-based I/O" ([DESIGN-MAP.md](../DESIGN-MAP.md)): code can only touch the
environment variables it was handed. Follows the pattern of `Directory` (#976, #1003) and the
network authorities (#930, NETWORK-CLIENT-V0.1): authority is issued by a builtin callable only
in `main` or a test (CWE-250), never by a `main(Capabilities caps)` parameter.*

## Problem

Before this, the only way a program read its environment was `secret_env("NAME", max)`, which
took a literal name but was **ambient**: any function, in any library the program imported,
could read any variable it could name. A dependency could read `AWS_SECRET_ACCESS_KEY` without
the program's author ever handing it anything (CWE-250, CWE-526), and there was no way at all to
read an ordinary, non-secret variable such as `LANG` or a configuration directory.

## Decisions

- **E1. Issuer.** `host_env("NAME1,NAME2")` → `Environment?` is callable only in `main` or a test
  (CWE-250), as `host_directory` and `host_tcp` are. The authority is passed to the code that
  needs it. `Environment` is an opaque host handle: it cannot be compared, printed, converted or
  constructed, and `host_close` revokes it.
- **E2. Named variables only.** The argument is a string literal of 1..32 names separated by
  commas, each once, as `host_directory`'s rights literal is (CWE-732): what the program may read
  is visible in review. A name is a portable variable name (POSIX.1-2017 §8.1): a letter or `_`
  followed by letters, digits and `_`, at most 128 bytes. There is no wildcard, no prefix and no
  way to list the environment. A name with `=` or NUL, or any other byte, is refused at compile
  time; the runtimes check the literal again and stop if the checker and they disagree.
- **E3. Reads.** `env_get(e, "NAME", max)` → `Tainted?`. The name is a string literal (so input
  cannot choose which variable is read). At compile time it must be granted by some `host_env`
  in the program (CWE-862); whether *the Environment passed* grants it can depend on which one
  reaches the call, so that is checked when the read runs, and a read of a name the given
  Environment does not grant stops the program (CWE-862): it is a programming error, and `none`
  would be mistaken for "not set". A closed Environment stops the program too (CWE-672).
- **E4. Untrusted, bounded values.** The value is set by whoever starts the program, so it is
  `Tainted` (CWE-20): it must go through a validator (`validate_ident`, `validate_path`,
  `validate_int`, …) before it is used where trusted text is required. `max` is explicit,
  0..2^20 bytes (as for `secret_env`); a limit outside that range, or a value longer than `max`,
  stops the program (CWE-789). The value is copied byte for byte.
- **E5. Absent is not empty.** `none` means the variable is not set; `""` means it is set and
  empty.
- **E6. No mutation.** There is no `setenv`/`unsetenv`/`putenv`. The process environment is
  shared, unsynchronised state: `setenv` while another thread or actor calls `getenv` is undefined
  behaviour in C (POSIX makes neither thread-safe), and changing variables such as `PATH`,
  `LD_PRELOAD` or `PYTHONPATH` changes which code a later process runs (CWE-426, CWE-427). A
  child's environment, when a real `run()` exists (S3a), will be given explicitly to that call.
- **E7. Set-ID processes.** In a set-user-ID or set-group-ID process (`AT_SECURE` on Linux,
  `issetugid()` on macOS) `host_env` gives `none`: the environment belongs to the less
  privileged caller, as glibc's `secure_getenv()` decides and as `host_arg_address` does for
  argv (SINK-TYPES-NETWORK-V0.1 C8). `secret_env` gives `none` there too (review rv35; the
  fail-closed choice, to be confirmed by David). Stage 0's check is weaker on macOS: Python has no
  `issetugid()`, so it compares real and effective user and group IDs only.
- **E8. Secrets.** `secret_env("NAME", max)` → `Secret?` keeps its form, but is now callable only
  in `main` or a test (CWE-250, CWE-526), and its name must be a portable name as in E2 (CWE-732).
  Without that, `secret_env("APP=X", 64)` would read the variable `APP` (glibc's `getenv("APP=X")`
  matches the entry `APP=X=…`, and so did the native runtime's prefix match), getting round the
  rule below (review rv35). The checker refuses such a name, and all three runtimes give `none`
  for one. The old accept test `secret_env_backslash_digits` (a name with a backslash) is now a
  reject test for the same reason: the Secret is read once and handed on, so no library
  reads the environment. A name read with `secret_env` may not also be granted by a `host_env`
  anywhere in the program (CWE-200), so a secret cannot be read again as text. Every existing
  caller in `lib/`, `tools/` and `tests/` already called it from `main` or a test, so none
  changed.
- **E8a. Grants in tests.** In a program with a `main`, a name read by code outside tests must be
  granted by a `host_env` outside tests: a grant made only in a test cannot reach `main`
  (review rv35). In a library compiled with its tests and no `main`, test grants count.
- **E9. Sendability.** `Environment` is **Move** (A4: host authorities): it is handed over by
  identity, never copied.

## Surface

```capstan
string mode_of(Environment e) {
    if (let raw = env_get(e, "APP_MODE", 64)) {
        if (let m = validate_ident(raw)) { return m; }
        return "invalid";
    }
    return "default";
}
int main() {
    if (let e = host_env("APP_MODE,LANG")) { println("mode " + mode_of(e)); }
    return 0;
}
```

## Implementation

| Part | Where |
|---|---|
| Checker: issuer rule, literal names, types, whole-program grant and secret checks | `compiler/checker.cap` (`host_env`, `env_get`, `check_env_names`), `compiler/ast.cap` |
| C runtime | `runtime/capstan_rt.h` (`cap_host_env`, `cap_env_get`) |
| Native runtime | `lib/native/rt.cap` (`rt_host_env`, `rt_env_get`), `compiler/native.cap` |
| Stage 0 | `bootstrap/capstan0.py` (`b_host_env`, `b_env_get`) |
| Agreement (C, native, stage 0) | `tests/env/env_ops.py`, `tests/env/env_ops.cap` |
| Rejects | `tests/reject/env_*.cap`, `tests/reject/secret_env_outside_main.cap` |
| Accept | `tests/accept/env_capability.cap` |

## Open

- Whether `secret_env` should instead take the authority (`secret_env(e, "NAME", max)`, with
  secret names marked in `host_env`'s literal). E8 closes the ambient read without a new surface;
  the authority form would let `main` delegate the read, at the cost of changing every
  `secret_env` call, including the CWE atlas's programs (which needs a `tools/k0/study.py` re-run).
- `secret_env` still does not remove the host's copy of the value (CWE-526, SPEC).
- Names are case-sensitive, as on POSIX. A Windows port would have to fold case when it compares
  a read with the grant, since the Windows environment is case-insensitive.
