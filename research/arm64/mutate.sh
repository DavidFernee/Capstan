#!/bin/bash
# Seeded-defect check for the A0/A1 tests: each mutant must make encoder_test fail.
# Usage: research/arm64/mutate.sh [path/to/capstanc-native]
# A surviving mutant fails the run, except the listed equivalent mutant.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
CAPSTANC=${1:-$ROOT/build/capstanc-native}
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
survivors=0
killed=0

mutant() { # file old new label [equivalent]
    cp "$ROOT"/research/arm64/{encoder,bytes,encoder_test}.cap "$WORK"/
    python3 -I -c 'import sys
p, o, n = sys.argv[1:4]
s = open(p).read()
if s.count(o) < 1: sys.exit("mutation site not found: " + o)
open(p, "w").write(s.replace(o, n, 1))' "$WORK/$1" "$2" "$3"
    if ! "$CAPSTANC" native -o "$WORK/t" --rt "$ROOT/lib/native/rt.cap" \
        "$WORK/encoder.cap" "$WORK/bytes.cap" "$WORK/encoder_test.cap" >/dev/null 2>&1; then
        echo "killed (compile error): $4"; killed=$((killed + 1)); return
    fi
    chmod +x "$WORK/t"
    if "$WORK/t" >/dev/null 2>&1; then
        if [ "${5:-}" = equivalent ]; then echo "equivalent (expected to survive): $4"
        else echo "SURVIVED: $4"; survivors=$((survivors + 1)); fi
    else
        echo "killed: $4"; killed=$((killed + 1))
    fi
}

mutant encoder.cap 'r <= 30' 'r <= 31' "register 31 accepted"
mutant encoder.cap 'r >= 0' 'r >= -1' "register -1 accepted"
mutant encoder.cap 'imm > 65535' 'imm > 65536' "movz imm16 bound off by one"
mutant encoder.cap '(hw << 21)' '(hw << 22)' "movz hw field position"
mutant encoder.cap 'shift != 48' 'shift != 64' "movz shift set"
mutant encoder.cap '0xAB000000' '0xAB200000' "adds base (extended-register form)"
mutant encoder.cap '(rm << 16) | (rn << 5) | rd;' '(rn << 16) | (rm << 5) | rd;' "adds operand order"
mutant encoder.cap '0xEB000000' '0xCB000000' "subs loses flag setting"
mutant encoder.cap 'delta > 1048572' 'delta > 1048576' "b.vs upper limit"
mutant encoder.cap 'delta < -1048576' 'delta < -1048580' "b.vs lower limit"
mutant encoder.cap 'if (delta % 4 != 0) { return none; }' '' "b.vs alignment"
mutant encoder.cap '0x54000006 |' '0x54000016 |' "b.vs becomes bc.vs"
mutant encoder.cap '0x54000006 |' '0x54000007 |' "b.vs becomes b.vc"
mutant encoder.cap '& 0x7FFFF' '& 0x3FFFF' "b.vs imm19 mask"
mutant encoder.cap '0xD65F0000' '0xD61F0000' "ret becomes br"
mutant bytes.cap '(word >> (8 * i))' '(word >> (8 * (3 - i)))' "big-endian emission"
mutant bytes.cap 'out.len() > limit - 4' 'out.len() > limit' "limit overrun"
mutant bytes.cap 'out.len() % 4 != 0 || ' '' "append alignment check"
mutant bytes.cap 'word > 0xFFFFFFFF' 'word > 0x1FFFFFFFF' "append word upper bound"
mutant bytes.cap 'word < 0 || ' '' "append word lower bound"
mutant bytes.cap 'if (current != a64_bvs_placeholder()) { return false; }' '' "patch any word"
mutant bytes.cap 'if (target == at) { return false; }' '' "zero displacement allowed"
mutant bytes.cap 'target > out.len() - 4' 'target > out.len()' "target past end"
mutant bytes.cap 'if (b < 0 || b > 255) { return none; }' '' "no byte-range check"
mutant bytes.cap 'at % 4 != 0 || ' '' "site alignment check"
mutant bytes.cap '(word << 8) | b' '(word << 8) | (b & 0x7F)' "read_word drops bit 7"
mutant bytes.cap '    if (let current = a64_read_word(out, at)) {' \
    '    if (at >= 0 && at + 4 <= out.len()) { out[at] = 6; }
    if (let current = a64_read_word(out, at)) {' "mutation before validation"
# A misaligned target always gives a displacement that is not a multiple of 4,
# which a64_bvs rejects, so removing this check alone cannot change behaviour.
mutant bytes.cap 'target % 4 != 0 || ' '' "target alignment check" equivalent

echo "mutants: $killed killed, $survivors unexpected survivor(s)"
[ "$survivors" -eq 0 ]
