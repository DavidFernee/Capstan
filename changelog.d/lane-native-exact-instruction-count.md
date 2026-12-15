- Native backend: `capstan native --x64 --count-instructions` builds an instrumented image that
  reports at exit, as the last line of standard error, exactly how many instructions it executed in
  its own image (`count: instructions=N`), the runtime and the collector included, with ASLR and DEP
  on and no writable and executable memory. It replaces valgrind's instruction count, which can no
  longer run a Capstan program (decisions 12 and 13 of 15 December 2026). The figure equals single-stepping
  the plain image with ptrace or gdb, and is the same in every run; an instrumented image hashes maps
  with a fixed key and is refused with `--release` and `--kernel`. Images built without the flag are
  byte-for-byte unchanged. The benchmark gate gates the figure per native benchmark (`instructions`
  in `bench/counter-limits.tsv`, limit n + n // 20).
