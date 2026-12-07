- CI boots Helm: a new workflow, `helm-boot.yml`, installs QEMU on ubuntu-24.04 and runs
  `tests/helm/boot.sh` on every push to main and on pull requests that touch the compiler, the
  native runtime, the kernel or the boot test. There a missing QEMU is a failure, not a deferral.
