#!/bin/sh
# Installed by the Makefile as build/capstanc and the other toolchain programs (decision 18): runs
# the compiled program beside it, "$0.bin", through bin/capstan-launch, which opens the directories
# its command line names and passes them already open. The program itself never opens a path
# taken from its command line.
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P) || exit 126
exec python3 -I -S "$here/../bin/capstan-launch" "$here/$(basename -- "$0").bin" "$@"
