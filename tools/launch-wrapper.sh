#!/bin/sh
# Installed by the Makefile as build/capstanc and the other toolchain programs (decision 18): runs
# the compiled program beside it, NAME.bin, through bin/capstan-launch, which opens the directories
# its command line names and passes them already open. The program itself never opens a path
# taken from its command line. The wrapper finds itself through any symlink (readlink -f), so a
# link to build/capstanc runs build/capstanc.bin, never whatever sits beside the link.
self=$(readlink -f -- "$0") || exit 126
here=$(dirname -- "$self")
exec python3 -I -S "$here/../bin/capstan-launch" "$self.bin" "$@"
