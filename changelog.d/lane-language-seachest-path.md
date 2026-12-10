- **Seachest membership is the module's pinned identity, not a file's path.** Whether a file
  was part of Seachest (whose names are visible everywhere and which alone may call the
  reserved `seachest_*` builtins) was decided by a `lib/seachest/` component in the path as
  written in the compiler and in the real path in stage 0. So a project under some
  `X/lib/seachest/t/` was Seachest to stage 0 and not to the compiler when compiled by a
  relative path (stage 0 refused a closure parameter named like another file's private
  function with CWE-694, which the compiler accepts), and the compiler refused the same file by
  absolute path (CWE-494) but accepted it by relative path. Now a file is Seachest only when
  its text is the text the compiler pins for its name (`compiler/seachest_pin.cap`,
  `seachest_member`), in the compiler, the native backend, the native workspace drivers and
  stage 0 alike; where it is and how its path is spelt make no difference. A copy of Seachest
  is recognised in a directory of any name. The compiler refuses (`error[CWE-494]`) a file
  directly in a `lib/seachest/` directory that is not Seachest, as before, and now also any file
  Seachest would run (a file one of its files imports, or the `builtins.cap` beside the
  program's `api.cap`) that is not Seachest, whatever its directory is called. A file further
  down a `lib/seachest/` directory (`lib/seachest/t/x.cap`) is an ordinary file and is no longer
  refused. The `builtins.cap` beside every `api.cap` of Seachest a program loads must be
  Seachest's even when the program imports it itself, and only Seachest may declare the
  functions the hash and password builtins compile to (`seachest_builtin_hash`,
  `seachest_builtin_verify_password`, ...): elsewhere they are refused (`error[CWE-494]`), and
  code generation calls them only in Seachest. Without this, a copy of Seachest in a directory
  of another name with a forged `builtins.cap` the program imported made `verify_password()`
  accept every password. Stage 0 refuses the same files the compiler refuses (CWE-494). The
  language server decides membership as the compiler does (it is now built with Seachest's
  pins), so a program importing Seachest shows no spurious errors there.
  `tests/unit/seachest_membership.py` (C, stage 0, native) and `tests/lsp/seachest.py` check
  these cases.
- **`pop()` is `T?` in generic inference too** (with #1041's fix to the closure lowering):
  `desc(xs.pop())` for a generic `desc<T>(T x)` is now accepted as `desc<int?>`, where it was
  refused with CWE-476.
