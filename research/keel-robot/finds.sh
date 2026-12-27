#!/bin/sh
# Has the simulated robot find four things on a practice field, and leaves for each the picture and the note that the accredited team gets, in build/finds.
#   research/keel-robot/finds.sh     after `make native`; about eight minutes on four cores
set -eu
cd "$(dirname "$0")/../.."; N=research/keel-robot; mkdir -p "$N/build/finds"
. "$N/sources.sh"
drawing; N=research/keel-robot
files=""; for f in $DRAWING_ONLY $ROBOT "$N/programs/finds.cap"; do
    case " $files " in *" $f "*) ;; *) files="$files $f";; esac
done
made="$N/build/finds.$$"; trap 'rm -f "$made"' EXIT
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$made" $files; chmod 700 "$made"
export made; printf '%s\n' 1 2 3 4 | xargs -P "$(nproc)" -I{} sh -c 'echo "find {}: $("$made" {})"'
