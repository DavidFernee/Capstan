- Main's CI after #1117: `tests/fs/fs_names.py` (from #1074) expected a volume that compares names
  byte for byte, which macOS's APFS is not; it now probes its volume, and where the volume folds
  names itself it expects the folding results (every other spelling refused, -24) from the real
  lookups, and runs the simulated search-only Linux kernels only where the volume compares bytes.
  The native systematic assurance workflow builds the test toolchain with the compiler, and
  `tests/unit/native_assurance_oracle.py` builds it before its timed generator build, which a
  first-use build of the toolchain could overrun.
