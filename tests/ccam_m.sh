#!/usr/bin/env bash
# Runs or checks CCAM v0.2-M validator programs (verification/ccam_m*.cap) together with the
# module pins the build generates (build/ccam_pins.cap, written by tools/privileged_table.py in
# the same run as build/privileged_table.cap; amendment 1, G2-4c). The validator calls the pins'
# functions, so a program built without them does not compile: there is no empty-table mode.
#
#   tests/ccam_m.sh test FILE...     bin/capstan test FILE... build/ccam_pins.cap
#   tests/ccam_m.sh check FILE...    build/capstanc check FILE... build/ccam_pins.cap
#
# CCAM_PINS=path overrides the pins (the pinned-fragment vectors use a table generated from
# tests/ccam/fragment-pins.txt).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PINS="${CCAM_PINS:-$ROOT/build/ccam_pins.cap}"
[[ -f "$PINS" ]] || { echo "tests/ccam_m.sh: $PINS is missing; run make build/ccam_pins.cap" >&2; exit 2; }
mode="$1"
shift
case "$mode" in
  test) exec "$ROOT/bin/capstan" test "$@" "$PINS" ;;
  check) exec "$ROOT/build/capstanc" check "$@" "$PINS" ;;
  *) echo "usage: tests/ccam_m.sh test|check FILE..." >&2; exit 2 ;;
esac
