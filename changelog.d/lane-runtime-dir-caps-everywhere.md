- Directory capabilities on macOS and in stage 0. `host_directory` and the `dir_*` operations gave
  none or `UNSUPPORTED` on macOS, which has neither `openat2` nor `O_PATH`, and stage 0 did not have
  them at all. The C runtime now resolves a name there one component at a time (`cap_fs_walk` in
  `runtime/capstan_rt.h`): each component is one name, never empty, `.` or `..`, opened with
  `openat(.., O_NOFOLLOW)` relative to the descriptor of the one before, so no step leaves the
  Directory, a symlink at any component is refused and not followed, and no path is resolved
  twice. A component on another device is refused, and a read uses the descriptor the walk opened.
  Linux keeps `openat2` and behaves as before; other platforms still give none.
  `-DCAP_FS_FORCE_WALK` selects the component-wise code on Linux so that the tests run it there.
  On macOS the Directory's descriptor is `O_RDONLY`, so every directory on the way must be
  readable, and `/tmp` and `/var` are symlinks: name `/private/tmp`.
- Stage 0 (`bootstrap/capstan0.py`) has `host_directory`, `host_close` for a Directory, `dir_sub`,
  `dir_read`, `dir_write`, `dir_create`, `dir_make`, `dir_remove`, `dir_list` and `dir_error`,
  making the C runtime's decisions in the same order with the same errors, through the same
  component-wise resolution (`os.open` with `dir_fd` and `O_NOFOLLOW`).
- Tests: `tests/fs/fs_ops.py` gains `--walk` (the component-wise C code, also under ASan+UBSan and
  for the 3,000-name listing) and `--stage0`, and `tests/run.sh` runs the full suite on macOS
  where it used to check only that `host_directory` gave none, which is the point of this change.
  New `tests/fs/fs_escape.py` tries all seven operations on 28 names (`..`, absolute paths, `.`
  and empty components, symlinks out of and inside the root as a last or inner component, a loop,
  a dangling link) and 14 candidate roots on the C backend, the component-wise C code, the native
  backend and stage 0, and checks that nothing inside or outside the root changed. Dropping
  `O_NOFOLLOW` from either walker fails both suites. The macOS code has run only on Linux so far.
