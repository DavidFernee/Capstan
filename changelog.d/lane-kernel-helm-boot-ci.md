- CI boots Helm: a new workflow, `helm-boot.yml`, installs QEMU on ubuntu-24.04 and runs
  `tests/helm/boot.sh` on every push to main and every pull request, so it can be a required
  check. There a missing QEMU is a failure, not a deferral.
