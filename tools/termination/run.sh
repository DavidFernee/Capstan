#!/usr/bin/env bash
# Termination census (D16): build tools/termination/census.cap with the compiler's own lexer and
# parser, run it on every tracked .cap file, and print the tables of
# docs/proposals/TERMINATION-V0.1.md section 2.
#
# Usage: tools/termination/run.sh [--list CLASS]
#   CAPSTANC  the compiler to build with (default build/capstanc; `make bootstrap` makes it)
#   CC        the C compiler (default cc)
#   --list    also print each loop or cycle of one class, for example
#             --list W:c:worklist, --list L:b:step, --list R:direct
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
CAPSTANC=${CAPSTANC:-$ROOT/build/capstanc}
CC=${CC:-cc}
OUT=$(mktemp -d)
trap 'rm -rf "$OUT"' EXIT
cd "$ROOT"
"$CAPSTANC" build -o "$OUT/census.c" compiler/ast.cap compiler/lexer.cap compiler/parser.cap \
    tools/termination/census.cap
"$CC" -std=gnu11 -O1 -w -Iruntime "$OUT/census.c" -o "$OUT/census"
git ls-files -z '*.cap' | xargs -0 -n 1000 python3 -I -S "$ROOT/bin/capstan-launch" "$OUT/census" > "$OUT/census.out"
python3 -I tools/termination/census.py "$OUT/census.out" --repo "$ROOT" "$@"
