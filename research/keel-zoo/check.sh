#!/bin/sh
# Builds every program of the zoo with the native Capstan compiler and runs its checks.
#   research/keel-zoo/check.sh          after `make native`, from anywhere
# The checks of the first-draft animals fail for the poses README.md lists.
set -eu
cd "$(dirname "$0")/../.."; . research/keel-zoo/sources.sh; mkdir -p "$Z/build"
for p in portrait aviary tank exhibit zoo_checks tiger tiger_checks kangaroo kangaroo_checks gorilla gorilla_checks; do
    build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o "$Z/build/$p" $ZOO "$Z/programs/$p.cap"; chmod 700 "$Z/build/$p"
done
bad=0
"$Z/build/tiger_checks" || bad=1
"$Z/build/kangaroo_checks" || bad=1
"$Z/build/gorilla_checks" || bad=1
part=0; while [ $part -le 17 ]; do "$Z/build/zoo_checks" $part || bad=1; part=$((part+1)); done
exit $bad
