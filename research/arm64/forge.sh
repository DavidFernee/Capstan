#!/bin/bash
# Inexpressibility check for the A0/A1 API: every program in forge/ that tries to
# put a word into an instruction buffer other than through an encoder (forging an
# A64Insn, writing a buffer's bytes, hiding an unresolved placeholder) must be
# refused by the compiler with the exact error its "// expect:" line names.
# forge/control.cap, which does the same things through the exported API, must
# compile and run, so a refusal for an unrelated reason cannot pass.
# Usage: research/arm64/forge.sh [path/to/capstanc-native]
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
CAPSTANC=${1:-$ROOT/build/capstanc-native}
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
cd "$ROOT"
failures=0
checked=0
for f in research/arm64/forge/*.cap; do
    expect=$(sed -n 's|^// expect: ||p' "$f" | head -1)
    if [ -z "$expect" ]; then echo "FAIL $f: no // expect: line"; failures=$((failures + 1)); continue; fi
    checked=$((checked + 1))
    set +e
    "$CAPSTANC" native -o "$WORK/t" --rt lib/native/rt.cap \
        research/arm64/encoder.cap research/arm64/bytes.cap "$f" > "$WORK/log" 2>&1
    status=$?
    set -e
    if [ "$expect" = compiles ]; then
        if [ $status -ne 0 ]; then echo "FAIL $f: control did not compile"; cat "$WORK/log"; failures=$((failures + 1)); continue; fi
        chmod 700 "$WORK/t"
        if ! "$WORK/t"; then echo "FAIL $f: control did not exit 0"; failures=$((failures + 1)); continue; fi
        echo "ok (compiles and runs): $f"
    elif [ $status -eq 0 ]; then
        echo "FAIL $f: compiled, but must be refused"; failures=$((failures + 1))
    elif ! grep -qF -- "$expect" "$WORK/log"; then
        echo "FAIL $f: refused, but not with: $expect"; cat "$WORK/log"; failures=$((failures + 1))
    else
        echo "ok (refused): $f"
    fi
done
echo "forge: $checked program(s), $failures failure(s)"
[ "$checked" -ge 11 ] && [ "$failures" -eq 0 ]
