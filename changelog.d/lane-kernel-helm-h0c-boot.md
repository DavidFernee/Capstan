- Helm boots (gate H0-C): `capstanc native --kernel` builds a kernel image with no C compiler,
  assembler, linker or boot loader; QEMU loads it through its PVH note, and it runs Capstan code
  in 64-bit kernel mode with read-only code pages and no-execute data, reports over the serial
  port and halts. `tests/helm/boot.sh` checks the clean boot, run-time check failures, unbounded
  recursion, CPUs without no-execute or RDRAND, CPU exceptions and page permissions. The Limine
  entry stub, linker script and their artifact test are removed, at David's decision (no
  third-party boot loader in the chain). See `docs/architecture/HELM-H0C-BOOT.md`.
