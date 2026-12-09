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
  refused. The language server does not verify pins, so it treats no file as Seachest.
  `tests/unit/seachest_membership.py` checks both spellings with the C backend, stage 0 and
  the native backend.
