- Directories reach programs as already-open handles (decision 18, which builds decision 8 as a
  launcher; SINK-TYPES-PATHS-V0.1 section 2.1). No runtime (C, native, stage 0) opens a path taken
  from the command line any more: `host_arg_directory` and `host_arg_parent` issue only descriptors
  listed by number in `CAPSTAN_PREOPENS`, read once before `main`, bound to the launched process
  and a digest of its arguments (so a program the launched one runs gets nothing), and kept open
  for the whole run; each issue is a duplicate, close-on-exec.
  The new launcher `bin/capstan-launch` opens, for every argument, the directory it names and the
  directory that holds its last name, as the runtimes did before, and passes them. `build/capstanc`,
  `build/capstanc-test`, `build/capstanc-native`, `build/capstanfmt` and the language servers are
  now built as `build/NAME.bin` behind a wrapper that runs them through the launcher, so existing
  command lines keep working; `capstan run`, the native drivers and the test harnesses run compiled
  programs through it. A program run without a launcher gets no Directory from any argument. This
  removes the pattern behind CodeQL's two path-injection alerts on `runtime/capstan_rt.h`.
  New tests: `tests/fs/fs_launch.py` and `tests/unit/no_path_opens.py`.
