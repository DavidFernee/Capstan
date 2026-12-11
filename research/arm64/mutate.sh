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
mutant encoder.cap '(rm << 16) | (rn << 5) | rd)' '(rn << 16) | (rm << 5) | rd)' "adds operand order"
mutant encoder.cap '0xEB000000' '0xCB000000' "subs loses flag setting"
mutant encoder.cap 'delta > 1048572' 'delta > 1048576' "b.vs upper limit"
mutant encoder.cap 'delta < -1048576' 'delta < -1048580' "b.vs lower limit"
mutant encoder.cap 'delta % 4 != 0 || ' '' "b.vs alignment"
mutant encoder.cap ' || delta == 0' '' "b.vs zero displacement (branch to itself) accepted"
mutant encoder.cap '0x54000006 |' '0x54000016 |' "b.vs becomes bc.vs"
mutant encoder.cap '0x54000006 |' '0x54000007 |' "b.vs becomes b.vc"
mutant encoder.cap '& 0x7FFFF' '& 0x3FFFF' "b.vs imm19 mask"
mutant encoder.cap '0xD65F0000' '0xD61F0000' "ret becomes br"
mutant bytes.cap '(word >> (8 * i))' '(word >> (8 * (3 - i)))' "big-endian emission"
mutant bytes.cap 'if (c.bytes.len() > c.limit - 4) { return false; }' \
    'if (c.bytes.len() > c.limit) { return false; }' "append limit overrun"
mutant bytes.cap 'if (c.bytes.len() > c.limit - 4) { return none; }' \
    'if (c.bytes.len() > c.limit) { return none; }' "placeholder limit overrun"
mutant bytes.cap 'limit < 4 || ' '' "non-positive limit accepted"
mutant bytes.cap 'limit % 4 != 0' 'limit % 2 != 0' "limit not a whole number of words"
mutant bytes.cap 'if (a64_pending_site(c, at) < 0) { return false; }' '' "patch any word"
mutant bytes.cap 'if (current == a64_bvs_placeholder()) { return i; }' 'return i;' "re-patch a resolved placeholder"
mutant bytes.cap 'target > c.bytes.len() - 4' 'target > c.bytes.len()' "target past end"
mutant bytes.cap 'at % 4 != 0 || ' '' "read_word alignment check"
mutant bytes.cap '(word << 8) | c.bytes[at + i]' '(word << 8) | (c.bytes[at + i] & 0x7F)' "read_word drops bit 7"
mutant bytes.cap '    if (a64_pending_site(c, at) < 0) { return false; }' \
    '    if (at >= 0 && at < c.bytes.len()) { c.bytes[at] = 6; }
    if (a64_pending_site(c, at) < 0) { return false; }' "mutation before validation"
mutant bytes.cap 'c.sites.push(at);' '' "placeholder site not recorded"
mutant bytes.cap 'c.pending += 1;' '' "placeholder not counted as pending"
mutant bytes.cap 'c.pending -= 1;' '' "resolution not counted"
mutant bytes.cap 'if (c.pending != 0) { return none; }' '' "bytes published with a placeholder unresolved"
mutant bytes.cap 'if (c.pending != 0) { return none; }' \
    'if (c.pending != 0) { return none; }
    if (c.limit > 0) { return c.bytes; }' "bytes returned by reference, not copied"
# A misaligned target always gives a displacement that is not a multiple of 4,
# which a64_bvs rejects, so removing this check alone cannot change behaviour.
mutant bytes.cap 'target % 4 != 0 || ' '' "target alignment check" equivalent

echo "mutants: $killed killed, $survivors unexpected survivor(s)"
[ "$survivors" -eq 0 ]
