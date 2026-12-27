#!/usr/bin/env bash
# The benchmark gate (tests/run.sh --full, nightly): Capstan's own deterministic counters, gated,
# and timed runs, reported. bench/gate.py says what it measures and how; bench/limits.py keeps the
# limits. It needs no valgrind and nothing that turns off ASLR or DEP (decision 12 of 15 December
# 2026): every program runs as it would for a user, with its start-up check in force.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec python3 -I "$ROOT/bench/gate.py" "$@"
