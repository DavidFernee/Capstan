#!/bin/sh
# Builds and runs the checks of calls.cap. Needs `make build/capstanc`. From anywhere.
set -e
cd "$(dirname "$0")/../../../.."; P=examples/shroud/schooner/phone
./bin/capstan build --strict -o build/calls-test $P/calls.cap $P/calls_test.cap
./bin/capstan-launch build/calls-test
