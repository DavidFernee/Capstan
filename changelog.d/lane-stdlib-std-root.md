- T1, the standard library's import root: `import std "name";` loads `name.cap` from the
  directory given by `capstanc --stdlib DIR`. `bin/capstan` (check, build, run, test, native and
  lsp) always passes its own `lib/std`, and stage 0 defaults to the `lib/std` beside it. A module
  name is lowercase letters, digits and `_` (otherwise CWE-22). Without `--stdlib` the import is
  an error, and nothing is read from the environment. The language server resolves std imports
  the same way. Drivers that don't know the root refuse the form (fail closed). Tested on the C
  and native backends, in stage 0 and in the language server (`tests/stdroot/`).
