#!/bin/sh
# The program behind tests/dancers.py, test_covered.py, test_reach.py and test_someone.py.
set -eu
cd "$(dirname "$0")/../.."; H=research/keel-k7; mkdir -p $H/build
build/capstanc-native native --strict --release --root . --rt lib/native/rt.cap -o $H/build/party-native $(python3 $H/sources.py party); chmod +x $H/build/party-native
