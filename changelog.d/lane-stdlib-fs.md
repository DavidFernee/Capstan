- std/fs host operations: directory capabilities, on the C and native backends. `host_directory(root, "rights")` is
  an issuer for `main` or a test. `dir_sub` attenuates rights, and closing a Directory revokes the
  ones made from it. `dir_read` and `dir_list` give untrusted input. `dir_write` replaces atomically
  (temporary file, fsync, rename, directory fsync), `dir_create` makes a new file whose content is
  complete before its name appears, and there are `dir_make`, `dir_remove` and `dir_error`. Every
  name is resolved beneath its Directory by `openat2` with no symlink, magic link, mount crossing,
  `.`, `..` or absolute path. Reads refuse FIFOs, devices and hard-linked files, so they can't
  block or leave the root (closing STDLIB-V06 finding 11). Errors carry no path or system message.
  Linux only, failing closed elsewhere. The native backend makes the same decisions in
  `lib/native/rt.cap`, through seven one-system-call intrinsics. The #871 evidence is re-pinned
  (`rt:stack_overflow` moves; `f`'s only changed bytes are that jump's displacement). Tested against a hostile tree (symlinks in and out, a held FIFO,
  hard links, traversal, rights, attenuation, revocation), also under ASan+UBSan with a collection
  at every allocation and on the native backend, and by a 3,000-name listing compared with
  Python on both backends (`tests/fs/`).
