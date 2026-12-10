# Reproducers for SINK-TYPES-PATHS-V0.1

These programs go with [SINK-TYPES-PATHS-V0.1.md](../SINK-TYPES-PATHS-V0.1.md), section 1. They
show what the compiler accepts today. They are named `.cap.txt` and kept out of `tests/` on
purpose: nothing in the proposal is implemented, so as tests they would fail, and a test that
pins today's acceptance would have to be deleted by the change it argues for.

Each was compiled with `capstanc build --release` and run on Linux x86-64, with two compilers:
`main` at `2cf6ae08` (the checker of that commit) and `lane/language/sink-stack` at `698a4462`.
Both accept and refuse the same programs. The runs were made with the first; the results are in
the table of section 1.

The directory they ran in:

```sh
mkdir -p box/uploads box/spool box/outdir box/a/b victim granted
echo victim-original > victim/target.txt; echo "outside secret" > victim/secret.txt
ln -s /etc/passwd box/uploads/report
ln -s ../../victim/target.txt box/uploads/out.txt
printf 'uploads/report' > box/manifest.txt; echo job > box/spool/job.txt; printf KEY > box/secret.key
ln -s ../victim granted/link; ln victim/secret.txt granted/hard
cd box
```

P24 to P27 are about the compiler's own driver and need no program of their own:

```sh
# P24: -o through a symbolic link replaces the link's target
ln -s ../victim/target.txt out.c && capstanc build -o out.c hello.cap    # victim/target.txt is now C source
# P25: any file the process can read, quoted back in a diagnostic
capstanc check /etc/passwd          # error: expected a name, found ':'  /  root:x:0:0:root:/root:/bin/bash
# P26: an import whose spelling is inside the project and whose file is not
ln -s ../../victim/outside.cap lib/inside.cap && capstanc check imp.cap  # accepted; import "../victim/outside.cap" is refused (CWE-22)
# P27: the standard library is whatever directory the argument names
capstanc check --stdlib fakestd imp3.cap                                 # accepted
```

`measure/` holds the scripts behind the figures of section 5. They change no file in the
repository: `resolve.py` and `measure_args.py` work on a copy of the tree (`TREE`), with a built
compiler (`CAPSTANC`).
