- Helm H0-C2: the kernel's memory region now runs from 0x20000000 to the end of usable RAM in
  the PVH memory map (at most 1 GiB) instead of a fixed 256 MiB, and `sysinfo` reports half of
  it, so the heap limit grows with the machine (about 192 MiB with 1 GiB, from 48 MiB). The
  minimum is now 576 MiB of RAM, down from 768 MiB. `tests/helm/boot.sh` holds 100 MiB live
  with 1 GiB, and checks that with 640 MiB the same program stops at the heap limit (CWE-400).
- Helm `ksys`, from the independent review: a zero-length mmap returns EINVAL, a write longer
  than 2^31 bytes returns EINVAL, and an RDRAND value of all ones counts as a failure and is
  retried.
