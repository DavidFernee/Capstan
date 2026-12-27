#!/bin/sh
# The package reader against damaged and hostile packages.   test.sh     (needs make build/capstanc)
set -eu
cd "$(dirname "$0")/../../../.."; G=examples/shroud/schooner/games
./bin/capstan test --strict lib/seachest/api.cap $G/package.cap $G/package_tests.cap
