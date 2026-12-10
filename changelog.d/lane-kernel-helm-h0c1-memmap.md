- Helm H0-C1: the kernel reads the PVH boot information's memory map through a bounded view
  (structure and map below the image, magic and version checked, at most 128 entries) before it
  uses any memory above its page tables, and refuses to run, with exit code 4, unless usable RAM
  covers its whole fixed layout (4 MiB to 768 MiB). `tests/helm/boot.sh` adds a 512 MiB machine,
  which must be refused.
